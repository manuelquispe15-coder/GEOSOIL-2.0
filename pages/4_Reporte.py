import streamlit as st

from modules.ui import apply_theme, sidebar, footer
from modules.report_pdf import generar_reporte_pdf, generar_reporte_ejercicios_pdf


apply_theme("Reporte PDF", "📄")
sidebar()

st.markdown(
    """
    <div class='hero'>
        <div class='eyebrow'>Documento de salida</div>
        <h1>Reporte técnico en PDF</h1>
        <p>
            Genera un documento científico individual o un informe consolidado
            con todos los ejercicios detectados en una fotografía.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

r = st.session_state.get("resultado")
resultados_multiples = st.session_state.get("resultados_rapidos", [])

if "pdf_generado" not in st.session_state:
    st.session_state["pdf_generado"] = None
if "pdf_multiples" not in st.session_state:
    st.session_state["pdf_multiples"] = None

if not r and not resultados_multiples:
    st.warning(
        "Primero procesa una muestra o clasifica los ejercicios de una fotografía "
        "en la página Clasificación."
    )
else:
    opciones = []
    if resultados_multiples:
        opciones.append("Informe consolidado de todos los ejercicios")
    if r:
        opciones.append("Informe individual del resultado principal")

    tipo_reporte = st.radio(
        "Seleccione el tipo de reporte",
        opciones,
        horizontal=True,
    )

    responsable = st.text_input(
        "Responsable",
        value="Manuel Quispe Rojas",
    )

    observaciones = st.text_area(
        "Observaciones técnicas",
        value="",
        placeholder=(
            "Ejemplo: datos obtenidos de una fotografía; valores verificados "
            "manualmente antes de la clasificación."
        ),
    )

    if tipo_reporte.startswith("Informe consolidado"):
        st.markdown("### Reporte conjunto")
        st.info(
            f"Se incluirán {len(resultados_multiples)} ejercicios en un único PDF: "
            "tabla resumen, datos de entrada, fracciones, SUCS, AASHTO, IG, "
            "alternativa seleccionada y estado de validación."
        )

        titulo = st.text_input(
            "Título del informe",
            value="Serie de ejercicios de clasificación de suelos",
        )

        st.dataframe(
            resultados_multiples,
            use_container_width=True,
            hide_index=True,
        )

        if st.button(
            "Generar PDF con todos los ejercicios",
            type="primary",
            use_container_width=True,
        ):
            try:
                st.session_state["pdf_multiples"] = generar_reporte_ejercicios_pdf(
                    resultados=resultados_multiples,
                    responsable=responsable,
                    titulo=titulo,
                    observaciones=observaciones,
                )
                st.success("El informe consolidado se generó correctamente.")
            except Exception as error:
                st.session_state["pdf_multiples"] = None
                st.error(f"No se pudo generar el informe consolidado: {error}")

        if st.session_state["pdf_multiples"] is not None:
            st.download_button(
                "Descargar PDF consolidado",
                data=st.session_state["pdf_multiples"],
                file_name="GEOSOIL_Ejercicios_Consolidados.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

    else:
        c1, c2 = st.columns(2)
        muestra = c1.text_input(
            "Identificación de la muestra",
            value=r.get("muestra") or "Muestra GEOSOIL-01",
        )
        c2.text_input(
            "Tipo de análisis",
            value="Resultado individual",
            disabled=True,
        )

        st.markdown("### Contenido del reporte individual")
        st.write(
            "Metadatos · Límites de Atterberg · D10, D30 y D60 · Cu y Cc · "
            "SUCS · AASHTO · IG · Gráficos · Interpretación técnica"
        )

        if st.button(
            "Generar reporte técnico individual",
            type="primary",
            use_container_width=True,
        ):
            try:
                st.session_state["pdf_generado"] = generar_reporte_pdf(
                    r,
                    muestra,
                    responsable,
                    observaciones,
                )
                st.success("El PDF individual se generó correctamente.")
            except Exception as error:
                st.session_state["pdf_generado"] = None
                st.error(f"No se pudo generar el PDF: {error}")

        if st.session_state["pdf_generado"] is not None:
            nombre_archivo = f"GEOSOIL_{muestra.replace(' ', '_')}.pdf"
            st.download_button(
                "Descargar reporte técnico individual",
                data=st.session_state["pdf_generado"],
                file_name=nombre_archivo,
                mime="application/pdf",
                use_container_width=True,
            )

    st.divider()

    if st.button("Iniciar un nuevo análisis", use_container_width=True):
        for clave in [
            "pdf_generado",
            "pdf_multiples",
            "resultado",
            "resultados_rapidos",
            "ejercicios_ocr",
            "texto_ocr_foto",
            "datos_excel",
            "datos_imagen",
            "granulometria",
            "clasificacion",
        ]:
            st.session_state.pop(clave, None)
        st.rerun()

footer()
