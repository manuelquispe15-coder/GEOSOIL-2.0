import streamlit as st
import pandas as pd

from modules.ui import apply_theme, sidebar, footer
from modules.excel_reader import leer_excel, extraer_datos
from modules.calculos import interpolar_d, interpolar_porcentaje, calcular_cu, calcular_cc
from modules.sucs import clasificar_sucs, clasificar_sucs_resumido
from modules.aashto import clasificar_aashto, calcular_gi
from modules.graficas import curva_granulometrica
from modules.plasticidad import carta_plasticidad
from modules.image_reader import (
    preparar_imagen,
    detectar_ejercicios_imagen,
    detectar_parametros,
)

apply_theme("Clasificación", "🧪")
sidebar()
st.markdown(
    "<div class='hero'><div class='eyebrow'>Motor de análisis</div>"
    "<h1>Clasificación científica de suelos</h1>"
    "<p>Importa un Excel o una fotografía, verifica los datos y calcula "
    "D10, D30, D60, Cu, Cc, SUCS, AASHTO e IG.</p></div>",
    unsafe_allow_html=True,
)


def demo():
    return {
        "proyecto": "Demostración GEOSOIL",
        "muestra": "Muestra DEMO-01",
        "calicata": "C-01",
        "lugar": "Ayacucho",
        "LL": 31.2,
        "LP": 16.0,
        "IP": 15.2,
        "tamices": ['3"', '2"', '1"', '3/4"', '3/8"', 'N°4', 'N°10', 'N°20', 'N°40', 'N°100', 'N°200'],
        "aberturas": [76.2, 50.8, 25.4, 19.05, 9.53, 4.75, 2.0, 0.85, 0.425, 0.15, 0.075],
        "porcentajes": [100, 97, 90, 85, 59, 43, 26, 20, 17, 13, 12],
        "advertencias": [],
        "fuente": "Muestra demostrativa",
    }


def limpiar():
    claves = [
        "datos_cargados",
        "resultado",
        "foto_bytes",
        "foto_nombre",
        "ejercicios_ocr",
        "texto_ocr_foto",
        "resultados_rapidos",
        "pdf_generado",
    ]
    for clave in claves:
        st.session_state.pop(clave, None)


def porcentaje_tamiz(tamices, aberturas, porcentajes, nombre, abertura):
    objetivo = nombre.upper().replace(" ", "").replace("º", "°")
    for t, p in zip(tamices, porcentajes):
        normal = (
            str(t)
            .upper()
            .replace(" ", "")
            .replace("º", "°")
            .replace("NO.", "N°")
            .replace("N.", "N°")
        )
        if objetivo in normal:
            return round(float(p), 2)
    return interpolar_porcentaje(aberturas, porcentajes, abertura)


def _opcion_equivalente(codigo, opciones_texto):
    if not opciones_texto:
        return ""
    opciones = [o.strip().upper() for o in str(opciones_texto).split(",") if o.strip()]

    def canon(s):
        s = s.replace(" ", "").upper()
        # SM-SC y SC-SM representan la misma condición fronteriza.
        if s in {"SM-SC", "SC-SM"}:
            return "SM-SC"
        if s in {"GM-GC", "GC-GM"}:
            return "GM-GC"
        return s

    codigo_canon = canon(codigo)
    for opcion in opciones:
        if canon(opcion) == codigo_canon:
            return opcion
    return "Ninguno" if codigo and " o " not in codigo and "?" not in codigo else "Requiere más datos"


def _guardar_resultado_rapido(fila):
    F = float(fila["Pasa N°200 (%)"])
    P4 = float(fila["Pasa N°4 (%)"])
    LL = float(fila["LL (%)"])
    no_plastico = bool(fila.get("No plástico", False))
    IP = 0.0 if no_plastico else float(fila["IP (%)"])
    detalle = clasificar_sucs_resumido(F, P4, LL, IP, no_plastico)

    aashto, desc_aashto = clasificar_aashto(F, LL, IP, None, None)
    aashto_nota = ""
    if F <= 35:
        aashto_nota = " Clasificación orientativa: faltan P10 y P40 para descartar A-1 o A-3."
    ig = calcular_gi(F, LL, IP)

    interpretacion = (
        f"El ejercicio contiene únicamente P200={F:.1f} %, P4={P4:.1f} %, "
        f"LL={LL:.1f} % e IP={'NP' if no_plastico else f'{IP:.1f} %'}. "
        f"La fracción estimada es {detalle['grava']:.1f} % de grava, "
        f"{detalle['arena']:.1f} % de arena y {detalle['finos']:.1f} % de finos. "
        f"El resultado SUCS es {detalle['codigo']} ({detalle['descripcion']}). "
        f"AASHTO: {aashto}, IG={ig}.{aashto_nota}"
    )

    st.session_state["resultado"] = {
        "proyecto": "Ejercicio leído desde fotografía",
        "muestra": f"Ejercicio {fila.get('Ejercicio', 'foto')}",
        "calicata": "-",
        "lugar": "-",
        "LL": LL,
        "LP": None,
        "IP": IP,
        "tamices": ["N°4", "N°200"],
        "aberturas": [4.75, 0.075],
        "porcentaje": [P4, F],
        "porcentajes": [P4, F],
        "D10": None,
        "D30": None,
        "D60": None,
        "Cu": None,
        "Cc": None,
        "pasa4": P4,
        "pasa10": None,
        "pasa40": None,
        "pasa200": F,
        "SUCS": detalle["codigo"],
        "desc_sucs": detalle["descripcion"],
        "AASHTO": aashto + ("*" if F <= 35 else ""),
        "desc_aashto": desc_aashto + aashto_nota,
        "GI": ig,
        "IG": ig,
        "interpretacion_cientifica": interpretacion,
        "fuente": "Imagen de ejercicio rápido",
        "analisis_rapido": True,
        "no_plastico": no_plastico,
        "advertencias": detalle["errores"],
    }


cab1, cab2 = st.columns([4, 1])
modo = cab1.radio(
    "Fuente de datos",
    ["Muestra demostrativa", "Archivo Excel", "Imagen PNG/JPEG"],
    horizontal=True,
)
if cab2.button("Limpiar", use_container_width=True):
    limpiar()
    st.rerun()

if modo == "Archivo Excel":
    archivo = st.file_uploader(
        "Selecciona el archivo de laboratorio",
        type=["xlsx", "xls"],
        key="excel_uploader",
    )
    if st.button(
        "Leer archivo Excel",
        type="primary",
        use_container_width=True,
        disabled=archivo is None,
    ):
        df = leer_excel(archivo)
        if df is None:
            st.error("No se pudo abrir el archivo. Instala xlrd para .xls y openpyxl para .xlsx.")
        else:
            try:
                datos = extraer_datos(df)
                datos["fuente"] = "Archivo Excel"
                datos["archivo"] = archivo.name
                st.session_state["datos_cargados"] = datos
                st.success("Archivo leído. Revisa los valores detectados antes de calcular.")
            except Exception as e:
                st.error(f"No se reconoció la tabla del Excel: {e}")

elif modo == "Imagen PNG/JPEG":
    foto = st.file_uploader(
        "Sube una foto clara del ejercicio o ficha",
        type=["png", "jpg", "jpeg"],
        key="foto_uploader",
    )
    tipo_imagen = st.radio(
        "Tipo de fotografía",
        [
            "Ejercicio rápido: P200, P4, LL e IP/NP",
            "Ficha completa: tabla granulométrica",
        ],
        horizontal=True,
        help=(
            "El primer modo sirve para exámenes como el de la fotografía: no exige D10, "
            "D30 ni D60 y no genera error por falta de una curva completa."
        ),
    )

    if foto is not None:
        foto_bytes = foto.getvalue()
        imagen = preparar_imagen(foto_bytes)
        st.image(imagen, caption="Imagen preparada para lectura", use_container_width=True)

        if tipo_imagen.startswith("Ejercicio rápido"):
            st.info(
                "GEOSOIL buscará uno o varios ejercicios. Los números reconocidos siempre "
                "aparecerán en una tabla editable para que puedas corregirlos antes de clasificar."
            )
            if st.button("Analizar fotografía", type="primary", use_container_width=True):
                with st.spinner("Leyendo P200, P4, LL e IP/NP..."):
                    ejercicios, texto, aviso = detectar_ejercicios_imagen(imagen)
                if not ejercicios:
                    ejercicios = [{
                        "Ejercicio": "1",
                        "Pasa N°200 (%)": None,
                        "Pasa N°4 (%)": None,
                        "LL (%)": None,
                        "IP (%)": None,
                        "No plástico": False,
                        "Opciones": "",
                        "Advertencia": "Completa los datos manualmente",
                    }]
                st.session_state["ejercicios_ocr"] = ejercicios
                st.session_state["texto_ocr_foto"] = texto
                if aviso:
                    st.warning(aviso)
                st.success("Lectura terminada. Corrige cualquier cifra dudosa y clasifica.")

            ejercicios = st.session_state.get("ejercicios_ocr")
            if ejercicios:
                with st.expander("Ver texto OCR utilizado para la detección"):
                    st.text_area(
                        "Texto reconocido",
                        st.session_state.get("texto_ocr_foto", ""),
                        height=220,
                    )

                st.markdown("### 1. Verificación de ejercicios detectados")
                tabla_ocr = pd.DataFrame(ejercicios)
                columnas = [
                    "Ejercicio",
                    "Pasa N°200 (%)",
                    "Pasa N°4 (%)",
                    "LL (%)",
                    "IP (%)",
                    "No plástico",
                    "Opciones",
                    "Advertencia",
                ]
                for col in columnas:
                    if col not in tabla_ocr:
                        tabla_ocr[col] = ""
                tabla_ocr = tabla_ocr[columnas]

                with st.form("form_ejercicios_foto"):
                    editada = st.data_editor(
                        tabla_ocr,
                        use_container_width=True,
                        hide_index=True,
                        num_rows="dynamic",
                        disabled=["Advertencia"],
                        column_config={
                            "Pasa N°200 (%)": st.column_config.NumberColumn(min_value=0.0, max_value=100.0, format="%.1f"),
                            "Pasa N°4 (%)": st.column_config.NumberColumn(min_value=0.0, max_value=100.0, format="%.1f"),
                            "LL (%)": st.column_config.NumberColumn(min_value=0.0, max_value=100.0, format="%.1f"),
                            "IP (%)": st.column_config.NumberColumn(min_value=0.0, max_value=100.0, format="%.1f"),
                            "No plástico": st.column_config.CheckboxColumn(),
                        },
                    )
                    clasificar_foto = st.form_submit_button(
                        "Clasificar los ejercicios",
                        type="primary",
                        use_container_width=True,
                    )

                if clasificar_foto:
                    resultados = []
                    for _, fila in editada.iterrows():
                        requeridos = [fila.get("Pasa N°200 (%)"), fila.get("Pasa N°4 (%)"), fila.get("LL (%)")]
                        ip_val = fila.get("IP (%)")
                        valor_np = fila.get("No plástico", False)
                        es_np = False if pd.isna(valor_np) else bool(valor_np)
                        if any(pd.isna(v) for v in requeridos) or (not es_np and pd.isna(ip_val)):
                            resultados.append({
                                "Ejercicio": str(fila.get("Ejercicio", "")),
                                "Pasa N°200 (%)": fila.get("Pasa N°200 (%)"),
                                "Pasa N°4 (%)": fila.get("Pasa N°4 (%)"),
                                "LL (%)": fila.get("LL (%)"),
                                "IP (%)": None if es_np else fila.get("IP (%)"),
                                "No plástico": es_np,
                                "SUCS": "Pendiente",
                                "Descripción": "Completa P200, P4, LL e IP o marca NP",
                                "AASHTO": "Pendiente",
                                "IG": None,
                                "Grava (%)": None,
                                "Arena (%)": None,
                                "Finos (%)": fila.get("Pasa N°200 (%)"),
                                "Línea A": None,
                                "Respuesta entre opciones": "",
                                "Estado": "Faltan datos",
                            })
                            continue

                        detalle = clasificar_sucs_resumido(
                            fila["Pasa N°200 (%)"],
                            fila["Pasa N°4 (%)"],
                            fila["LL (%)"],
                            0.0 if es_np else fila["IP (%)"],
                            es_np,
                        )
                        codigo_mostrado = "Revisar datos" if detalle["errores"] else detalle["codigo"]
                        descripcion_mostrada = (
                            "La fotografía contiene valores físicamente incompatibles; corrígelos en la tabla."
                            if detalle["errores"] else detalle["descripcion"]
                        )
                        F = float(fila["Pasa N°200 (%)"])
                        P4 = float(fila["Pasa N°4 (%)"])
                        LL = float(fila["LL (%)"])
                        IP = 0.0 if es_np else float(fila["IP (%)"])
                        aashto, _desc_aashto = clasificar_aashto(F, LL, IP, None, None)
                        ig = calcular_gi(F, LL, IP)

                        resultados.append({
                            "Ejercicio": str(fila.get("Ejercicio", "")),
                            "Pasa N°200 (%)": F,
                            "Pasa N°4 (%)": P4,
                            "LL (%)": LL,
                            "IP (%)": None if es_np else IP,
                            "No plástico": es_np,
                            "SUCS": codigo_mostrado,
                            "Descripción": descripcion_mostrada,
                            "AASHTO": aashto,
                            "IG": ig,
                            "Grava (%)": detalle["grava"],
                            "Arena (%)": detalle["arena"],
                            "Finos (%)": detalle["finos"],
                            "Línea A": detalle["linea_a"],
                            "Respuesta entre opciones": (
                                "Corrige los datos" if detalle["errores"]
                                else _opcion_equivalente(detalle["codigo"], fila.get("Opciones", ""))
                            ),
                            "Estado": "; ".join(detalle["errores"]) if detalle["errores"] else ("Completa" if detalle["completa"] else "Faltan Cu y Cc para definir W/P"),
                        })
                    st.session_state["resultados_rapidos"] = resultados
                    st.session_state["ejercicios_ocr"] = editada.to_dict("records")

                resultados = st.session_state.get("resultados_rapidos")
                if resultados:
                    st.markdown("### 2. Resultados de clasificación")
                    st.dataframe(pd.DataFrame(resultados), use_container_width=True, hide_index=True)

                    opciones_ej = [r["Ejercicio"] for r in resultados if r["SUCS"] not in {"Pendiente", "Revisar datos"}]
                    if opciones_ej:
                        elegido = st.selectbox("Ejercicio para guardar como resultado principal", opciones_ej)
                        if st.button("Guardar este ejercicio y abrirlo en Gráficas/Informe", use_container_width=True):
                            filas = st.session_state.get("ejercicios_ocr", [])
                            fila_elegida = next((f for f in filas if str(f.get("Ejercicio")) == str(elegido)), None)
                            if fila_elegida:
                                _guardar_resultado_rapido(fila_elegida)
                                st.success("Ejercicio guardado. Ya puedes abrir Gráficas o Informe.")

        else:
            st.info(
                "Este modo conserva el flujo original para fichas con varias aberturas de tamiz. "
                "Si la imagen solo tiene P200, P4, LL e IP, utiliza el modo Ejercicio rápido."
            )
            if st.button("Reconocer LL, LP e IP", type="primary", use_container_width=True):
                ejercicios, texto, aviso = detectar_ejercicios_imagen(imagen)
                st.session_state["texto_ocr_foto"] = texto
                if aviso:
                    st.warning(aviso)

            detectados = detectar_parametros(st.session_state.get("texto_ocr_foto", ""))
            with st.form("form_imagen_completa"):
                c1, c2, c3 = st.columns(3)
                ll = c1.number_input("LL (%)", 0.0, 200.0, float(detectados.get("LL") or 0.0))
                lp = c2.number_input("LP (%)", 0.0, 200.0, float(detectados.get("LP") or 0.0))
                ip_sugerido = detectados.get("IP")
                if ip_sugerido is None and ll >= lp:
                    ip_sugerido = ll - lp
                ip = c3.number_input("IP (%)", 0.0, 200.0, float(ip_sugerido or 0.0))
                base = pd.DataFrame({
                    "Tamiz": ["N°4", "N°10", "N°40", "N°200"],
                    "Abertura (mm)": [4.75, 2.00, 0.425, 0.075],
                    "Porcentaje que pasa (%)": [None, None, None, None],
                })
                tabla_foto = st.data_editor(base, use_container_width=True, hide_index=True, num_rows="dynamic")
                guardar_foto = st.form_submit_button("Guardar datos de la imagen", type="primary", use_container_width=True)
            if guardar_foto:
                st.session_state["datos_cargados"] = {
                    "proyecto": "Análisis desde imagen",
                    "muestra": foto.name,
                    "calicata": "-",
                    "lugar": "-",
                    "LL": ll,
                    "LP": lp,
                    "IP": ip,
                    "tamices": tabla_foto["Tamiz"].tolist(),
                    "aberturas": tabla_foto["Abertura (mm)"].tolist(),
                    "porcentajes": tabla_foto["Porcentaje que pasa (%)"].tolist(),
                    "advertencias": ["Datos obtenidos de una fotografía: verifica cada cifra."],
                    "fuente": "Imagen PNG/JPEG",
                }
                st.success("Datos de la imagen guardados. Ahora confirma y calcula.")

else:
    st.info("Usa esta opción para comprobar que el programa funciona antes de la exposición.")
    if st.button("Cargar demostración", type="primary", use_container_width=True):
        st.session_state["datos_cargados"] = demo()
        st.success("Demostración cargada.")


d = st.session_state.get("datos_cargados")
if d:
    st.markdown("## 1. Verificación de datos de ficha completa")
    st.caption("Corrige cualquier valor antes del cálculo.")
    for aviso in d.get("advertencias", []):
        st.warning(aviso)

    with st.form("form_calculo"):
        c1, c2, c3 = st.columns(3)
        LL = c1.number_input("Límite líquido, LL (%)", 0.0, 200.0, float(d.get("LL") or 0.0))
        LP = c2.number_input("Límite plástico, LP (%)", 0.0, 200.0, float(d.get("LP") or 0.0))
        IP = c3.number_input(
            "Índice de plasticidad, IP (%)",
            0.0,
            200.0,
            float(d.get("IP") if d.get("IP") is not None else max(LL - LP, 0.0)),
        )

        tabla = pd.DataFrame({
            "Tamiz": d.get("tamices", []),
            "Abertura (mm)": d.get("aberturas", []),
            "Porcentaje que pasa (%)": d.get("porcentajes", []),
        })
        tabla_editada = st.data_editor(
            tabla,
            use_container_width=True,
            hide_index=True,
            num_rows="dynamic",
            key="editor_calculo",
        )
        calcular = st.form_submit_button("Confirmar valores y calcular", type="primary", use_container_width=True)

    if calcular:
        try:
            trabajo = tabla_editada.copy()
            trabajo["Abertura (mm)"] = pd.to_numeric(trabajo["Abertura (mm)"], errors="coerce")
            trabajo["Porcentaje que pasa (%)"] = pd.to_numeric(trabajo["Porcentaje que pasa (%)"], errors="coerce")
            trabajo = trabajo.dropna(subset=["Abertura (mm)", "Porcentaje que pasa (%)"])
            trabajo = trabajo[trabajo["Abertura (mm)"] > 0]
            if len(trabajo) < 4:
                raise ValueError(
                    "Para calcular D10, D30, D60, Cu y Cc se requieren al menos cuatro pares. "
                    "Si tu foto solo contiene P200, P4, LL e IP, usa el modo Ejercicio rápido."
                )

            tamices = trabajo["Tamiz"].fillna("").astype(str).tolist()
            aberturas = trabajo["Abertura (mm)"].astype(float).tolist()
            porcentajes = trabajo["Porcentaje que pasa (%)"].astype(float).tolist()
            if any(p < 0 or p > 100 for p in porcentajes):
                raise ValueError("Todos los porcentajes pasantes deben estar entre 0 y 100.")

            d10 = interpolar_d(aberturas, porcentajes, 10)
            d30 = interpolar_d(aberturas, porcentajes, 30)
            d60 = interpolar_d(aberturas, porcentajes, 60)
            cu = calcular_cu(d10, d60)
            cc = calcular_cc(d10, d30, d60)

            p4 = porcentaje_tamiz(tamices, aberturas, porcentajes, "N°4", 4.75)
            p10 = porcentaje_tamiz(tamices, aberturas, porcentajes, "N°10", 2.00)
            p40 = porcentaje_tamiz(tamices, aberturas, porcentajes, "N°40", 0.425)
            p200 = porcentaje_tamiz(tamices, aberturas, porcentajes, "N°200", 0.075)
            if p200 is None:
                raise ValueError("Falta el porcentaje que pasa el tamiz N.° 200.")

            sucs, desc_sucs = clasificar_sucs(p200, LL, IP, cu, cc, p4)
            aashto, desc_aashto = clasificar_aashto(p200, LL, IP, p10, p40)
            ig = calcular_gi(p200, LL, IP)

            fraccion_gruesa = 100 - p200
            grava = max(0.0, 100 - (p4 if p4 is not None else 100))
            arena = max(0.0, (p4 if p4 is not None else 100) - p200)
            linea_a = 0.73 * (LL - 20)
            texto_d = (
                f"D10={d10:.4f} mm, D30={d30:.4f} mm y D60={d60:.4f} mm. "
                if None not in (d10, d30, d60)
                else "La curva no cubre todos los porcentajes necesarios para determinar D10, D30 y D60. "
            )
            texto_coef = (
                f"Cu={cu:.2f} y Cc={cc:.2f}. "
                if cu is not None and cc is not None
                else "Cu y Cc no son determinables sin D10, D30 y D60. "
            )
            interpretacion = (
                f"La muestra presenta {fraccion_gruesa:.1f}% de fracción gruesa y {p200:.1f}% de finos; "
                f"aproximadamente {grava:.1f}% corresponde a grava y {arena:.1f}% a arena. "
                + texto_d
                + texto_coef
                + f"En la carta de plasticidad, IP={IP:.1f}% se contrasta con la línea A ({linea_a:.1f}%). "
                + f"La clasificación obtenida es SUCS {sucs} ({desc_sucs}) y AASHTO {aashto}, con IG={ig}."
            )

            r = {
                **d,
                "LL": float(LL),
                "LP": float(LP),
                "IP": float(IP),
                "tamices": tamices,
                "aberturas": aberturas,
                "porcentaje": porcentajes,
                "D10": d10,
                "D30": d30,
                "D60": d60,
                "Cu": cu,
                "Cc": cc,
                "pasa4": p4,
                "pasa10": p10,
                "pasa40": p40,
                "pasa200": p200,
                "SUCS": sucs,
                "desc_sucs": desc_sucs,
                "AASHTO": aashto,
                "desc_aashto": desc_aashto,
                "GI": ig,
                "IG": ig,
                "interpretacion_cientifica": interpretacion,
                "analisis_rapido": False,
            }
            st.session_state["resultado"] = r
            st.success("Cálculo completado correctamente. Abre Reporte para descargar el PDF.")
        except Exception as e:
            st.error(f"No fue posible calcular: {e}")

r = st.session_state.get("resultado")
if r:
    st.markdown("## Resultado principal")
    st.markdown(
        f"<div class='result'><h3>SUCS {r['SUCS']} · {r['desc_sucs']}</h3>"
        f"<p><b>AASHTO:</b> {r['AASHTO']} · <b>IG:</b> {r['GI']}</p>"
        f"<p>{r['interpretacion_cientifica']}</p></div>",
        unsafe_allow_html=True,
    )

    for aviso in r.get("advertencias", []):
        st.warning(aviso)

    cols = st.columns(7)
    items = [
        ("LL", r.get("LL"), "%"),
        ("LP", r.get("LP"), "%"),
        ("IP", r.get("IP"), "%"),
        ("D10", r.get("D10"), "mm"),
        ("Cu", r.get("Cu"), ""),
        ("Cc", r.get("Cc"), ""),
        ("IG", r.get("GI"), ""),
    ]
    for col, (et, val, un) in zip(cols, items):
        col.metric(et, "N/D" if val is None else f"{val:.2f} {un}".strip())

    if r.get("analisis_rapido"):
        tab1, tab2 = st.tabs(["Carta de plasticidad", "Tabla científica"])
        with tab1:
            st.pyplot(carta_plasticidad(r["LL"], r["IP"]), use_container_width=True)
        with tab2:
            st.dataframe(
                pd.DataFrame({
                    "Parámetro": ["LL", "IP", "Pasa N.° 4", "Pasa N.° 200", "SUCS", "AASHTO", "IG"],
                    "Resultado": [r["LL"], "NP" if r.get("no_plastico") else r["IP"], r["pasa4"], r["pasa200"], r["SUCS"], r["AASHTO"], r["GI"]],
                }),
                use_container_width=True,
                hide_index=True,
            )
        st.caption("D10, D30, D60, Cu y Cc aparecen como N/D porque el ejercicio no proporciona una curva granulométrica completa.")
    else:
        tab1, tab2, tab3 = st.tabs(["Curva granulométrica", "Carta de plasticidad", "Tabla científica"])
        with tab1:
            st.pyplot(curva_granulometrica(r["aberturas"], r["porcentaje"]), use_container_width=True)
        with tab2:
            st.pyplot(carta_plasticidad(r["LL"], r["IP"]), use_container_width=True)
        with tab3:
            st.dataframe(
                pd.DataFrame({
                    "Parámetro": ["LL", "LP", "IP", "D10", "D30", "D60", "Cu", "Cc", "Pasa N.° 200", "SUCS", "AASHTO", "IG"],
                    "Resultado": [r["LL"], r["LP"], r["IP"], r["D10"], r["D30"], r["D60"], r["Cu"], r["Cc"], r["pasa200"], r["SUCS"], r["AASHTO"], r["GI"]],
                }),
                use_container_width=True,
                hide_index=True,
            )

footer()
