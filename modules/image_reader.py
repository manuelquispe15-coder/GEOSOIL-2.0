from __future__ import annotations

import io
import re
import unicodedata
from collections import Counter
from typing import Any

from PIL import Image, ImageEnhance, ImageFilter, ImageOps


_NUM_RE = re.compile(r"(?:NP|N\.?\s*P\.?|[-+]?\d[\dOoIl.,/ ]*)", re.IGNORECASE)


def _abrir_imagen(archivo) -> Image.Image:
    if isinstance(archivo, Image.Image):
        imagen = archivo.copy()
    elif isinstance(archivo, (bytes, bytearray)):
        imagen = Image.open(io.BytesIO(archivo))
    else:
        imagen = Image.open(archivo)
    return ImageOps.exif_transpose(imagen).convert("RGB")


def preparar_imagen(archivo) -> Image.Image:
    """Abre y mejora una fotografía sin destruir el texto original."""
    imagen = _abrir_imagen(archivo)
    imagen.thumbnail((2400, 2400))
    gris = ImageOps.grayscale(imagen)
    gris = ImageOps.autocontrast(gris, cutoff=1)
    gris = ImageEnhance.Contrast(gris).enhance(1.55)
    gris = gris.filter(ImageFilter.SHARPEN)
    return gris


def _sin_acentos(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )


def _normalizar_etiqueta(texto: str) -> str:
    texto = _sin_acentos(texto).lower()
    texto = texto.replace("º", "°")
    texto = re.sub(r"\s+", " ", texto)
    return texto.strip()


def _valor_numerico(raw: str | None) -> tuple[float | None, bool]:
    """Convierte errores OCR frecuentes (335→33.5, 791→79.1, NP→0)."""
    if not raw:
        return None, False
    limpio = raw.strip().upper()
    if re.search(r"\bN\s*\.?\s*P\s*\.?\b", limpio) or limpio == "NP":
        return 0.0, True

    limpio = limpio.replace(",", ".")
    limpio = re.sub(r"(?<=\d)[/\\](?=\d)", ".", limpio)
    limpio = limpio.replace("O", "0").replace("o", "0")
    limpio = limpio.replace("I", "1").replace("l", "1").replace("|", "1")
    limpio = re.sub(r"[^0-9.+-]", "", limpio)
    if not limpio or limpio in {".", "+", "-"}:
        return None, False

    # Mantener un único punto decimal.
    if limpio.count(".") > 1:
        partes = limpio.split(".")
        limpio = partes[0] + "." + "".join(partes[1:])
    try:
        valor = abs(float(limpio))
    except ValueError:
        return None, False

    # Valores de estos ejercicios están entre 0 y 100. El OCR suele omitir el punto.
    while valor > 100:
        valor /= 10.0
    return round(valor, 2), False


def _extraer_valor_lineas(texto: str, campo: str) -> tuple[float | None, bool]:
    normal = _sin_acentos(texto).lower()
    token = r"(?P<valor>n\s*\.?\s*p\s*\.?|[-+]?\d[\dOoIl.,/ ]{0,8})"
    patrones = {
        "p200": rf"(?:p|r)?asante[\s\S]{{0,12}}?(?:n|no)?[\s\S]{{0,8}}?(?:2[0o9]{{2}}|[0o]{{2}})[\s=:—_-]{{0,12}}{token}",
        "p4": rf"(?:p|r)?asante[\s\S]{{0,12}}?(?:n|no)?[\s\S]{{0,8}}?4\b[\s=:—_-]{{0,12}}{token}",
        "LL": rf"[lr]?imi[\s\S]{{0,6}}?te[\s\S]{{0,12}}?(?:l[\s\S]{{0,10}}?quido|iquido)[\s=:—_-]{{0,12}}{token}",
        "IP": rf"(?:in)?dice[\s\S]{{0,20}}?p[\s\S]{{0,5}}?l[\s\S]{{0,12}}?stic[\s\S]{{0,12}}?[\s=:—_-]{{0,12}}{token}",
    }
    m = re.search(patrones[campo], normal, flags=re.IGNORECASE)
    if m:
        valor, np_flag = _valor_numerico(m.group("valor"))
        if valor is not None:
            return valor, np_flag

    # Respaldo por ventanas de líneas para textos más limpios.
    lineas = [l.strip() for l in texto.splitlines() if l.strip()]
    etiquetas = {
        "p200": re.compile(r"(?:p|r)?asante.*(?:2[0o9]{2}|00)", re.IGNORECASE),
        "p4": re.compile(r"(?:p|r)?asante.*(?:n|no)?\s*[°*º]?\s*4\b", re.IGNORECASE),
        "LL": re.compile(r"[lr]?imite.*(?:liquido|iquido)", re.IGNORECASE),
        "IP": re.compile(r"(?:indice|dice).*(?:plastico|plastic)", re.IGNORECASE),
    }
    for i, linea in enumerate(lineas):
        if not etiquetas[campo].search(_sin_acentos(linea)):
            continue
        cola = linea.split("=", 1)[1] if "=" in linea else "\n".join(lineas[i + 1:i + 3])
        if campo == "IP" and re.search(r"\bN\s*\.?\s*P\s*\.?\b", cola, flags=re.IGNORECASE):
            return 0.0, True
        for encontrado in _NUM_RE.findall(cola):
            valor, np_flag = _valor_numerico(encontrado)
            if valor is not None:
                return valor, np_flag
    return None, False


def _seleccionar_candidato(valores: list[float | None]) -> float | None:
    validos = [round(float(v), 2) for v in valores if v is not None and 0 <= float(v) <= 100]
    if not validos:
        return None
    conteo = Counter(validos)
    mas_comun, frecuencia = conteo.most_common(1)[0]
    if frecuencia > 1:
        return mas_comun
    # Si todos son distintos, la mediana es más estable que el primer OCR.
    orden = sorted(validos)
    return orden[len(orden) // 2]


def _extraer_opciones(texto: str) -> list[str]:
    opciones: list[str] = []
    for m in re.finditer(
        r"(?im)^\s*[a-d]\s*[\)\.]\s*(Ninguno|[GSMCOWPLH?]{1,3}(?:\s*[-/]\s*[GSMCOWPLH?]{1,3})?)",
        texto,
    ):
        opcion = m.group(1).upper().replace(" ", "")
        if opcion == "NINGUNO":
            opcion = "Ninguno"
        if opcion not in opciones:
            opciones.append(opcion)
    return opciones


def _analizar_bloque(textos: list[str], numero: int | str) -> dict[str, Any]:
    candidatos: dict[str, list[float | None]] = {"p200": [], "p4": [], "LL": [], "IP": []}
    np_detectado = False
    for texto in textos:
        for campo in candidatos:
            valor, es_np = _extraer_valor_lineas(texto, campo)
            candidatos[campo].append(valor)
            if campo == "IP" and es_np:
                np_detectado = True

    p200 = _seleccionar_candidato(candidatos["p200"])
    p4_vals = [v for v in candidatos["p4"] if v is not None]
    # P4 necesariamente debe ser mayor o igual que P200.
    p4_validos = [v for v in p4_vals if p200 is None or v >= p200]
    p4 = _seleccionar_candidato(p4_validos or p4_vals)

    ip = 0.0 if np_detectado else _seleccionar_candidato(candidatos["IP"])
    ll_vals = [v for v in candidatos["LL"] if v is not None]
    ll_validos = [v for v in ll_vals if ip is None or v >= ip]
    ll = _seleccionar_candidato(ll_validos or ll_vals)

    texto_unido = "\n".join(textos)
    advertencias: list[str] = []
    if p200 is None:
        advertencias.append("No se reconoció P200")
    if p4 is None:
        advertencias.append("No se reconoció P4")
    if ll is None:
        advertencias.append("No se reconoció LL")
    if ip is None:
        advertencias.append("No se reconoció IP")
    if p200 is not None and p4 is not None and p4 < p200:
        advertencias.append("P4 no puede ser menor que P200")
    if ll is not None and ip is not None and ip > ll:
        advertencias.append("IP es mayor que LL; revisa el dato leído")

    return {
        "Ejercicio": str(numero),
        "Pasa N°200 (%)": p200,
        "Pasa N°4 (%)": p4,
        "LL (%)": ll,
        "IP (%)": ip,
        "No plástico": bool(np_detectado),
        "Opciones": ", ".join(_extraer_opciones(texto_unido)),
        "Advertencia": "; ".join(advertencias),
        "texto_ocr": texto_unido,
    }


def _localizar_preguntas(imagen: Image.Image):
    import pytesseract

    datos = pytesseract.image_to_data(
        imagen,
        lang="spa+eng",
        config="--psm 6",
        output_type=pytesseract.Output.DICT,
    )
    marcas: list[tuple[int, int]] = []
    for texto, izquierda, arriba, confianza in zip(
        datos.get("text", []), datos.get("left", []), datos.get("top", []), datos.get("conf", [])
    ):
        token = str(texto).strip()
        try:
            conf = float(confianza)
        except (TypeError, ValueError):
            conf = -1
        m = re.fullmatch(r"(\d{1,2})\s*[.\-]+", token)
        if m and conf >= 20 and int(izquierda) < imagen.width * 0.75:
            marcas.append((int(m.group(1)), int(arriba)))

    # Elimina repeticiones y conserva el primer marcador vertical de cada pregunta.
    unicas: dict[int, int] = {}
    for numero, y in sorted(marcas, key=lambda x: x[1]):
        unicas.setdefault(numero, y)
    return sorted(unicas.items(), key=lambda x: x[1])


def _segmentar_por_pregunta(texto: str) -> dict[int, str]:
    patron = re.compile(
        r"(?im)^\s*-?\s*(\d{1,2})\s*[.\-]+\s*(?=(?:p|r)?asante)",
        re.IGNORECASE,
    )
    coincidencias = list(patron.finditer(texto))
    bloques: dict[int, str] = {}
    for i, m in enumerate(coincidencias):
        inicio = m.start()
        fin = coincidencias[i + 1].start() if i + 1 < len(coincidencias) else len(texto)
        bloques[int(m.group(1))] = texto[inicio:fin]
    return bloques


def detectar_ejercicios_imagen(imagen: Image.Image) -> tuple[list[dict[str, Any]], str, str | None]:
    """Detecta uno o varios ejercicios con P200, P4, LL e IP/NP.

    La salida siempre es editable en la interfaz; el OCR nunca se usa como dato definitivo.
    """
    try:
        import pytesseract
    except Exception:
        return [], "", (
            "El OCR no está instalado. Completa manualmente P200, P4, LL e IP en la tabla."
        )

    preparada = imagen.copy() if isinstance(imagen, Image.Image) and imagen.mode == "L" else preparar_imagen(imagen)
    try:
        marcas = _localizar_preguntas(preparada)
        textos_globales = [
            pytesseract.image_to_string(preparada, lang="spa+eng", config="--psm 6"),
            pytesseract.image_to_string(preparada, lang="spa+eng", config="--psm 11"),
        ]
        # El modo PSM 6 conserva mejor la numeración de varios ejercicios.
        segmentos_globales = _segmentar_por_pregunta(textos_globales[0])

        ejercicios: list[dict[str, Any]] = []
        if marcas:
            for indice, (numero, y) in enumerate(marcas):
                siguiente_y = marcas[indice + 1][1] if indice + 1 < len(marcas) else preparada.height
                margen_sup = max(0, y - 16)
                margen_inf = min(preparada.height, max(margen_sup + 40, siguiente_y - 4))
                # Amplía el texto para OCR; conserva casi todo el ancho por fotos inclinadas.
                recorte = preparada.crop((max(0, int(preparada.width * 0.18)), margen_sup, preparada.width, margen_inf))
                recorte = recorte.resize((recorte.width * 2, recorte.height * 2))
                recorte = ImageOps.autocontrast(recorte)
                textos = [
                    pytesseract.image_to_string(recorte, lang="spa+eng", config="--psm 6"),
                    pytesseract.image_to_string(recorte, lang="spa+eng", config="--psm 11"),
                    pytesseract.image_to_string(recorte, lang="spa+eng", config="--psm 3"),
                ]
                analisis = _analizar_bloque(textos, numero)
                # El OCR global se usa solo para completar campos que el recorte no leyó.
                if numero in segmentos_globales:
                    respaldo = _analizar_bloque([segmentos_globales[numero]], numero)
                    for campo in ["Pasa N°200 (%)", "Pasa N°4 (%)", "LL (%)", "IP (%)"]:
                        if analisis.get(campo) is None and respaldo.get(campo) is not None:
                            analisis[campo] = respaldo[campo]
                    if not analisis.get("No plástico") and respaldo.get("No plástico"):
                        analisis["No plástico"] = True
                        analisis["IP (%)"] = 0.0
                    if not analisis.get("Opciones") and respaldo.get("Opciones"):
                        analisis["Opciones"] = respaldo["Opciones"]
                    # Recalcula advertencias después de completar valores.
                    avisos = []
                    if analisis.get("Pasa N°200 (%)") is None:
                        avisos.append("No se reconoció P200")
                    if analisis.get("Pasa N°4 (%)") is None:
                        avisos.append("No se reconoció P4")
                    if analisis.get("LL (%)") is None:
                        avisos.append("No se reconoció LL")
                    if analisis.get("IP (%)") is None:
                        avisos.append("No se reconoció IP")
                    if (analisis.get("Pasa N°200 (%)") is not None and analisis.get("Pasa N°4 (%)") is not None
                            and analisis["Pasa N°4 (%)"] < analisis["Pasa N°200 (%)"]):
                        avisos.append("P4 no puede ser menor que P200")
                    if (analisis.get("LL (%)") is not None and analisis.get("IP (%)") is not None
                            and analisis["IP (%)"] > analisis["LL (%)"]):
                        avisos.append("IP es mayor que LL; revisa el dato leído")
                    analisis["Advertencia"] = "; ".join(avisos)
                ejercicios.append(analisis)
        else:
            ejercicios.append(_analizar_bloque(textos_globales, "1"))

        # Descarta falsos bloques sin ningún dato reconocido.
        ejercicios = [
            e for e in ejercicios
            if any(e.get(c) is not None for c in ["Pasa N°200 (%)", "Pasa N°4 (%)", "LL (%)", "IP (%)"])
        ]
        texto = "\n\n--- OCR alternativo ---\n\n".join(textos_globales)
        aviso = None
        if not ejercicios:
            aviso = "No se detectó una estructura clara. Puedes añadir una fila y escribir los datos manualmente."
        return ejercicios, texto, aviso
    except Exception as exc:
        return [], "", (
            "No fue posible completar el reconocimiento automático. "
            f"Escribe los datos manualmente. Detalle técnico: {exc}"
        )


def extraer_texto_ocr(imagen: Image.Image) -> tuple[str, str | None]:
    """Compatibilidad con la versión anterior: devuelve el OCR global."""
    ejercicios, texto, aviso = detectar_ejercicios_imagen(imagen)
    return texto, aviso


def _buscar_numero(texto: str, patrones: list[str]) -> float | None:
    for patron in patrones:
        m = re.search(patron, texto, flags=re.IGNORECASE)
        if m:
            valor, _ = _valor_numerico(m.group(1))
            if valor is not None:
                return valor
    return None


def detectar_parametros(texto: str) -> dict[str, Any]:
    """Detecta LL, LP e IP cuando aparecen claramente rotulados."""
    limpio = texto.replace("º", "°")
    ll = _buscar_numero(limpio, [r"(?:L\.?\s*L\.?|limite\s+liquido)\s*[:=]?\s*([\d.,/]+)"])
    lp = _buscar_numero(limpio, [r"(?:L\.?\s*P\.?|limite\s+plastico)\s*[:=]?\s*([\d.,/]+)"])
    ip_np = re.search(r"(?:I\.?\s*P\.?|indice\s+(?:de\s+)?plasticidad)\s*[:=]?\s*N\.?P\.?", limpio, flags=re.IGNORECASE)
    ip = 0.0 if ip_np else _buscar_numero(limpio, [r"(?:I\.?\s*P\.?|indice\s+(?:de\s+)?plasticidad)\s*[:=]?\s*([\d.,/]+)"])
    if ip is None and ll is not None and lp is not None:
        ip = max(ll - lp, 0.0)
    return {"LL": ll, "LP": lp, "IP": ip, "texto_ocr": texto}
