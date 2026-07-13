from __future__ import annotations

import os
from io import BytesIO
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    PageBreak,
    KeepTogether,
)

from modules.graficas import curva_granulometrica
from modules.plasticidad import carta_plasticidad

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
LOGO_UNSCH = os.path.join(ASSETS_DIR, "logo de la unsch.jpeg")
LOGO_MINAS = os.path.join(ASSETS_DIR, "baner de ingenieria.jpeg")

AZUL_OSCURO = colors.HexColor("#12324A")
AZUL_MEDIO = colors.HexColor("#176B87")
AZUL_CLARO = colors.HexColor("#EAF3F7")
GRIS_TEXTO = colors.HexColor("#334E68")
GRIS_BORDE = colors.HexColor("#BCCCDC")
GRIS_FONDO = colors.HexColor("#F7FAFC")
VERDE = colors.HexColor("#147D64")
DORADO = colors.HexColor("#E5A100")


def _figura_png(fig) -> BytesIO:
    bio = BytesIO()
    fig.savefig(bio, format="png", dpi=220, bbox_inches="tight", facecolor="white")
    bio.seek(0)
    return bio


def _fmt(valor, dec=2):
    if valor is None:
        return "N/D"
    try:
        return f"{float(valor):.{dec}f}"
    except (TypeError, ValueError):
        return str(valor)


def _safe(value, default="-"):
    if value is None or str(value).strip() == "":
        return default
    return str(value)


def _encabezado_y_pie(canvas, doc):
    canvas.saveState()
    ancho, alto = A4

    # Encabezado institucional
    if os.path.exists(LOGO_UNSCH):
        canvas.drawImage(
            LOGO_UNSCH,
            1.45 * cm,
            alto - 2.15 * cm,
            width=1.35 * cm,
            height=1.35 * cm,
            preserveAspectRatio=True,
            mask="auto",
        )

    if os.path.exists(LOGO_MINAS):
        canvas.drawImage(
            LOGO_MINAS,
            ancho - 4.25 * cm,
            alto - 2.58 * cm,
            width=3.75 * cm,
            height=2.18 * cm,
            preserveAspectRatio=True,
            mask="auto",
        )

    canvas.setFillColor(AZUL_OSCURO)
    canvas.setFont("Helvetica-Bold", 8.2)
    canvas.drawCentredString(
        ancho / 2,
        alto - 1.02 * cm,
        "UNIVERSIDAD NACIONAL DE SAN CRISTOBAL DE HUAMANGA",
    )
    canvas.setFont("Helvetica-Bold", 7.4)
    canvas.drawCentredString(
        ancho / 2,
        alto - 1.38 * cm,
        "FACULTAD DE INGENIERIA DE MINAS, GEOLOGIA Y CIVIL",
    )
    canvas.setFont("Helvetica", 7.1)
    canvas.setFillColor(GRIS_TEXTO)
    canvas.drawCentredString(
        ancho / 2,
        alto - 1.73 * cm,
        "GEOSOIL - Sistema automatizado de clasificacion geotecnica",
    )

    canvas.setStrokeColor(AZUL_MEDIO)
    canvas.setLineWidth(0.9)
    canvas.line(1.45 * cm, alto - 2.35 * cm, ancho - 1.45 * cm, alto - 2.35 * cm)

    # Pie de pagina
    canvas.setStrokeColor(GRIS_BORDE)
    canvas.setLineWidth(0.45)
    canvas.line(1.45 * cm, 1.28 * cm, ancho - 1.45 * cm, 1.28 * cm)
    canvas.setFillColor(colors.HexColor("#627D98"))
    canvas.setFont("Helvetica", 7.1)
    canvas.drawString(1.45 * cm, 0.84 * cm, "Informe tecnico de clasificacion de suelos")
    canvas.drawRightString(ancho - 1.45 * cm, 0.84 * cm, f"Pagina {doc.page}")
    canvas.restoreState()


def _tabla_estilo_cientifico(tabla: Table, encabezado=True):
    comandos = [
        ("GRID", (0, 0), (-1, -1), 0.35, GRIS_BORDE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.1),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if encabezado:
        comandos.extend([
            ("BACKGROUND", (0, 0), (-1, 0), AZUL_OSCURO),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ALIGN", (0, 0), (-1, 0), "CENTER"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRIS_FONDO]),
        ])
    tabla.setStyle(TableStyle(comandos))
    return tabla


def generar_reporte_pdf(r: dict, muestra: str, responsable: str, observaciones: str = "") -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2.0 * cm,
        leftMargin=2.0 * cm,
        topMargin=3.05 * cm,
        bottomMargin=1.75 * cm,
        title="Informe tecnico de clasificacion geotecnica de suelos",
        author=responsable,
        subject="Resultados de granulometria, plasticidad, SUCS y AASHTO",
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="TituloGeo",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=16,
        leading=19,
        textColor=AZUL_OSCURO,
        alignment=TA_CENTER,
        spaceAfter=5,
    ))
    styles.add(ParagraphStyle(
        name="SubtituloDocumento",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#526D82"),
        spaceAfter=13,
    ))
    styles.add(ParagraphStyle(
        name="SeccionGeo",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11.2,
        leading=14,
        textColor=AZUL_MEDIO,
        spaceBefore=10,
        spaceAfter=6,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="CuerpoGeo",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9.2,
        leading=13.5,
        alignment=TA_JUSTIFY,
        textColor=GRIS_TEXTO,
        spaceAfter=6,
    ))
    styles.add(ParagraphStyle(
        name="TextoTabla",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=7.8,
        leading=9.5,
        textColor=GRIS_TEXTO,
    ))
    styles.add(ParagraphStyle(
        name="NotaGeo",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=7.8,
        leading=10.5,
        textColor=colors.HexColor("#627D98"),
    ))
    styles.add(ParagraphStyle(
        name="PieFigura",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=8,
        leading=10.5,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#526D82"),
        spaceBefore=4,
        spaceAfter=8,
    ))
    styles.add(ParagraphStyle(
        name="ResultadoClave",
        parent=styles["BodyText"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=16,
        alignment=TA_CENTER,
        textColor=AZUL_OSCURO,
    ))

    story = [
        Paragraph("INFORME TECNICO DE CLASIFICACION GEOTECNICA DE SUELOS", styles["TituloGeo"]),
        Paragraph(
            "Determinacion de parametros granulometricos, indice de grupo y clasificacion mediante los sistemas SUCS y AASHTO",
            styles["SubtituloDocumento"],
        ),
    ]

    def P(texto):
        return Paragraph(_safe(texto), styles["TextoTabla"])

    meta = [
        [P("Muestra"), P(muestra), P("Fecha de emision"), P(datetime.now().strftime("%d/%m/%Y"))],
        [P("Responsable"), P(responsable), P("Calicata"), P(r.get("calicata"))],
        [P("Proyecto"), P(r.get("proyecto")), P("Progresiva"), P(r.get("progresiva"))],
        [P("Ubicacion"), P(r.get("lugar")), P("Profundidad"), P(r.get("profundidad"))],
    ]
    tabla_meta = Table(meta, colWidths=[2.55 * cm, 6.15 * cm, 2.6 * cm, 4.95 * cm])
    tabla_meta.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), AZUL_CLARO),
        ("BACKGROUND", (2, 0), (2, -1), AZUL_CLARO),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.35, GRIS_BORDE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story += [tabla_meta, Spacer(1, 8)]

    story += [
        Paragraph("1. OBJETIVO", styles["SeccionGeo"]),
        Paragraph(
            "Determinar los diametros caracteristicos D10, D30 y D60, los coeficientes de uniformidad y curvatura, el indice de grupo y la clasificacion geotecnica de la muestra mediante los sistemas SUCS y AASHTO, a partir de la distribucion granulometrica y los limites de consistencia proporcionados.",
            styles["CuerpoGeo"],
        ),
        Paragraph("2. METODOLOGIA DE CALCULO", styles["SeccionGeo"]),
        Paragraph(
            "Los diametros efectivos se obtuvieron por interpolacion semilogaritmica de la curva granulometrica. El coeficiente de uniformidad se calculo como Cu = D60 / D10 y el coeficiente de curvatura como Cc = D30^2 / (D10 x D60). La clasificacion SUCS considero el porcentaje pasante del tamiz N. 200, la fraccion gruesa predominante, la gradacion y la posicion del suelo en la carta de plasticidad. La clasificacion AASHTO y el indice de grupo se determinaron con los porcentajes pasantes y los limites de Atterberg.",
            styles["CuerpoGeo"],
        ),
        Paragraph("3. RESULTADOS", styles["SeccionGeo"]),
    ]

    resultados = [
        [P("Parametro"), P("Resultado"), P("Unidad o criterio")],
        [P("Limite liquido (LL)"), P(_fmt(r.get("LL"))), P("%")],
        [P("Limite plastico (LP)"), P(_fmt(r.get("LP"))), P("%")],
        [P("Indice de plasticidad (IP)"), P(_fmt(r.get("IP"))), P("%")],
        [P("Diametro efectivo D10"), P(_fmt(r.get("D10"), 4)), P("mm")],
        [P("Diametro D30"), P(_fmt(r.get("D30"), 4)), P("mm")],
        [P("Diametro D60"), P(_fmt(r.get("D60"), 4)), P("mm")],
        [P("Coeficiente de uniformidad (Cu)"), P(_fmt(r.get("Cu"))), P("Adimensional")],
        [P("Coeficiente de curvatura (Cc)"), P(_fmt(r.get("Cc"))), P("Adimensional")],
        [P("Pasa tamiz N. 200"), P(_fmt(r.get("pasa200"))), P("%")],
        [P("Indice de grupo (IG)"), P(_safe(r.get("GI"))), P("AASHTO M 145")],
    ]
    tr = Table(resultados, colWidths=[7.1 * cm, 3.0 * cm, 6.15 * cm], repeatRows=1)
    story += [_tabla_estilo_cientifico(tr), Spacer(1, 8)]

    clasificacion = Table([
        [Paragraph("CLASIFICACION SUCS", styles["NotaGeo"]), Paragraph("CLASIFICACION AASHTO", styles["NotaGeo"])],
        [Paragraph(_safe(r.get("SUCS")), styles["ResultadoClave"]), Paragraph(_safe(r.get("AASHTO")), styles["ResultadoClave"])],
        [P(r.get("desc_sucs")), P(r.get("desc_aashto"))],
    ], colWidths=[8.1 * cm, 8.1 * cm])
    clasificacion.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), AZUL_OSCURO),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("BACKGROUND", (0, 1), (-1, 1), AZUL_CLARO),
        ("GRID", (0, 0), (-1, -1), 0.45, GRIS_BORDE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, 1), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story += [clasificacion]

    story += [
        Paragraph("4. INTERPRETACION TECNICA", styles["SeccionGeo"]),
        Paragraph(_safe(r.get("interpretacion_cientifica"), "No se dispone de interpretacion automatica."), styles["CuerpoGeo"]),
    ]

    if observaciones.strip():
        story += [
            Paragraph("5. OBSERVACIONES DEL RESPONSABLE", styles["SeccionGeo"]),
            Paragraph(observaciones, styles["CuerpoGeo"]),
        ]

    es_rapido = bool(r.get("analisis_rapido"))
    story += [PageBreak()]

    if not es_rapido:
        fig1 = curva_granulometrica(r["aberturas"], r["porcentaje"])
        story += [
            Paragraph("5. CURVA GRANULOMETRICA", styles["SeccionGeo"]),
            Paragraph(
                "La curva representa el porcentaje de material que pasa en funcion de la abertura de tamiz. La escala logaritmica del eje horizontal facilita la identificacion de los diametros caracteristicos.",
                styles["CuerpoGeo"],
            ),
            Image(_figura_png(fig1), width=16.5 * cm, height=9.2 * cm),
            Paragraph(
                "<b>Figura 1.</b> Curva granulometrica de la muestra de suelo en escala semilogaritmica.",
                styles["PieFigura"],
            ),
        ]
    else:
        story += [
            Paragraph("5. ALCANCE DEL EJERCICIO RAPIDO", styles["SeccionGeo"]),
            Paragraph(
                "La fotografia proporciono solamente los porcentajes pasantes de los tamices N. 4 y N. 200, el limite liquido y el indice de plasticidad o la condicion no plastica. Por esta razon no corresponde calcular D10, D30, D60, Cu ni Cc, y no se presenta una curva granulometrica completa.",
                styles["CuerpoGeo"],
            ),
        ]

    fig2 = carta_plasticidad(r["LL"], r["IP"])
    numero_figura = 2 if not es_rapido else 1
    story += [
        Paragraph("6. CARTA DE PLASTICIDAD", styles["SeccionGeo"]),
        Image(_figura_png(fig2), width=15.8 * cm, height=9.8 * cm),
        Paragraph(
            f"<b>Figura {numero_figura}.</b> Posicion del ejercicio en la carta de plasticidad de Casagrande con referencia a la linea A y al limite LL = 50.",
            styles["PieFigura"],
        ),
    ]

    conclusiones = [
        f"La muestra fue clasificada como {_safe(r.get('SUCS'))} mediante el sistema SUCS y como {_safe(r.get('AASHTO'))} mediante el sistema AASHTO.",
        f"El indice de grupo calculado fue IG = {_safe(r.get('GI'))}, parametro complementario para valorar el comportamiento relativo del material dentro de la clasificacion AASHTO.",
    ]
    if es_rapido:
        conclusiones.insert(
            1,
            "La clasificacion SUCS se obtuvo a partir de P200, P4, LL e IP/NP. Los parametros D10, D30, D60, Cu y Cc no se determinaron porque el ejercicio no incluyo una curva granulometrica completa.",
        )
    else:
        conclusiones.insert(
            1,
            f"Los diametros caracteristicos obtenidos fueron D10 = {_fmt(r.get('D10'), 4)} mm, D30 = {_fmt(r.get('D30'), 4)} mm y D60 = {_fmt(r.get('D60'), 4)} mm.",
        )
        conclusiones.insert(
            2,
            f"Los coeficientes calculados fueron Cu = {_fmt(r.get('Cu'))} y Cc = {_fmt(r.get('Cc'))}; estos parametros describen la uniformidad y la forma de la distribucion granulometrica.",
        )
    story += [Paragraph("7. CONCLUSIONES", styles["SeccionGeo"])]
    for i, texto in enumerate(conclusiones, start=1):
        story.append(Paragraph(f"{i}. {texto}", styles["CuerpoGeo"]))

    story += [
        Paragraph("8. REFERENCIAS", styles["SeccionGeo"]),
        Paragraph(
            "American Association of State Highway and Transportation Officials. (2021). <i>AASHTO M 145: Standard specification for classification of soils and soil-aggregate mixtures for highway construction purposes</i>. AASHTO.",
            styles["NotaGeo"],
        ),
        Spacer(1, 4),
        Paragraph(
            "ASTM International. (2020). <i>ASTM D2487-17e1: Standard practice for classification of soils for engineering purposes (Unified Soil Classification System)</i>. ASTM International.",
            styles["NotaGeo"],
        ),
        Spacer(1, 4),
        Paragraph(
            "Das, B. M., & Sobhan, K. (2018). <i>Principles of geotechnical engineering</i> (9th ed.). Cengage Learning.",
            styles["NotaGeo"],
        ),
        Spacer(1, 10),
        Paragraph(
            "Nota tecnica: los resultados dependen de la calidad de los datos suministrados. La validacion final corresponde al profesional responsable y debe complementarse con los ensayos, normas y controles aplicables al proyecto.",
            styles["NotaGeo"],
        ),
    ]

    doc.build(story, onFirstPage=_encabezado_y_pie, onLaterPages=_encabezado_y_pie)
    return buffer.getvalue()


def generar_reporte_ejercicios_pdf(
    resultados: list[dict],
    responsable: str,
    titulo: str = "Serie de ejercicios de clasificación de suelos",
    observaciones: str = "",
) -> bytes:
    """Genera un único PDF con todos los ejercicios rápidos detectados en una fotografía."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.65 * cm,
        leftMargin=1.65 * cm,
        topMargin=3.05 * cm,
        bottomMargin=1.75 * cm,
        title="Informe consolidado de ejercicios de clasificación geotécnica",
        author=responsable,
        subject="Resultados consolidados SUCS y AASHTO",
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="MultiTitulo",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=15.5,
        leading=18.5,
        textColor=AZUL_OSCURO,
        alignment=TA_CENTER,
        spaceAfter=5,
    ))
    styles.add(ParagraphStyle(
        name="MultiSubtitulo",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9.2,
        leading=12.5,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#526D82"),
        spaceAfter=11,
    ))
    styles.add(ParagraphStyle(
        name="MultiSeccion",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=13.5,
        textColor=AZUL_MEDIO,
        spaceBefore=8,
        spaceAfter=5,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="MultiCuerpo",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=8.8,
        leading=12.6,
        alignment=TA_JUSTIFY,
        textColor=GRIS_TEXTO,
        spaceAfter=5,
    ))
    styles.add(ParagraphStyle(
        name="MultiTabla",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=7.0,
        leading=8.4,
        textColor=GRIS_TEXTO,
    ))
    styles.add(ParagraphStyle(
        name="MultiMini",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=7.6,
        leading=9.7,
        textColor=GRIS_TEXTO,
    ))
    styles.add(ParagraphStyle(
        name="MultiClave",
        parent=styles["BodyText"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        leading=15,
        alignment=TA_CENTER,
        textColor=AZUL_OSCURO,
    ))
    styles.add(ParagraphStyle(
        name="MultiNota",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=7.5,
        leading=9.5,
        textColor=colors.HexColor("#627D98"),
    ))

    def P(texto, estilo="MultiTabla"):
        return Paragraph(_safe(texto), styles[estilo])

    validos = [r for r in resultados if isinstance(r, dict)]
    story = [
        Paragraph("INFORME CONSOLIDADO DE CLASIFICACIÓN GEOTÉCNICA", styles["MultiTitulo"]),
        Paragraph(
            "Resultados conjuntos de ejercicios rápidos procesados mediante los sistemas SUCS y AASHTO",
            styles["MultiSubtitulo"],
        ),
    ]

    meta = [
        [P("Título"), P(titulo), P("Fecha"), P(datetime.now().strftime("%d/%m/%Y"))],
        [P("Responsable"), P(responsable), P("Ejercicios incluidos"), P(str(len(validos)))],
        [P("Fuente de datos"), P("Fotografía o registro de ejercicio"), P("Sistema"), P("GEOSOIL")],
    ]
    tm = Table(meta, colWidths=[2.6 * cm, 7.2 * cm, 2.8 * cm, 4.6 * cm])
    tm.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), AZUL_CLARO),
        ("BACKGROUND", (2, 0), (2, -1), AZUL_CLARO),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.35, GRIS_BORDE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story += [tm, Spacer(1, 8)]

    story += [
        Paragraph("1. OBJETIVO", styles["MultiSeccion"]),
        Paragraph(
            "Consolidar en un único documento los datos y resultados de todos los ejercicios "
            "detectados en una fotografía, de modo que cada caso pueda revisarse sin generar "
            "un archivo separado. La clasificación SUCS se obtiene con P200, P4, LL e IP/NP; "
            "la clasificación AASHTO e índice de grupo se reportan como apoyo cuando los datos "
            "disponibles permiten una determinación orientativa.",
            styles["MultiCuerpo"],
        ),
        Paragraph("2. RESUMEN GENERAL", styles["MultiSeccion"]),
    ]

    resumen = [[
        P("Ej."), P("P200"), P("P4"), P("LL"), P("IP/NP"),
        P("SUCS"), P("AASHTO"), P("IG"), P("Opción"), P("Estado")
    ]]
    for r in validos:
        ip_txt = "NP" if r.get("No plástico") else _fmt(r.get("IP (%)"), 1)
        resumen.append([
            P(r.get("Ejercicio")),
            P(_fmt(r.get("Pasa N°200 (%)"), 1)),
            P(_fmt(r.get("Pasa N°4 (%)"), 1)),
            P(_fmt(r.get("LL (%)"), 1)),
            P(ip_txt),
            P(r.get("SUCS")),
            P(r.get("AASHTO")),
            P(_safe(r.get("IG"))),
            P(r.get("Respuesta entre opciones")),
            P(r.get("Estado")),
        ])
    tr = Table(
        resumen,
        colWidths=[
            0.75 * cm, 1.25 * cm, 1.25 * cm, 1.1 * cm, 1.2 * cm,
            1.3 * cm, 1.55 * cm, 0.8 * cm, 2.1 * cm, 5.0 * cm
        ],
        repeatRows=1,
    )
    story += [_tabla_estilo_cientifico(tr), Spacer(1, 8)]

    story += [
        Paragraph("3. RESULTADOS POR EJERCICIO", styles["MultiSeccion"]),
        Paragraph(
            "Cada ficha reúne los datos reconocidos, las fracciones estimadas y la clasificación. "
            "D10, D30, D60, Cu y Cc no se incluyen porque estos ejercicios no proporcionan una "
            "curva granulométrica completa.",
            styles["MultiCuerpo"],
        ),
    ]

    for idx, r in enumerate(validos, start=1):
        ip_txt = "NP" if r.get("No plástico") else f"{_fmt(r.get('IP (%)'), 1)} %"
        detalle = [
            [P("Dato"), P("Resultado"), P("Dato"), P("Resultado")],
            [P("Pasa N.° 200"), P(f"{_fmt(r.get('Pasa N°200 (%)'), 1)} %"),
             P("Pasa N.° 4"), P(f"{_fmt(r.get('Pasa N°4 (%)'), 1)} %")],
            [P("Límite líquido"), P(f"{_fmt(r.get('LL (%)'), 1)} %"),
             P("Índice plástico"), P(ip_txt)],
            [P("Grava"), P(f"{_fmt(r.get('Grava (%)'), 1)} %"),
             P("Arena"), P(f"{_fmt(r.get('Arena (%)'), 1)} %")],
            [P("Finos"), P(f"{_fmt(r.get('Finos (%)'), 1)} %"),
             P("Línea A"), P(_fmt(r.get("Línea A"), 2))],
        ]
        td = Table(detalle, colWidths=[3.35 * cm, 4.55 * cm, 3.35 * cm, 4.55 * cm])
        td.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), AZUL_OSCURO),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("BACKGROUND", (0, 1), (0, -1), AZUL_CLARO),
            ("BACKGROUND", (2, 1), (2, -1), AZUL_CLARO),
            ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
            ("FONTNAME", (2, 1), (2, -1), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.35, GRIS_BORDE),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))

        clasif = Table([
            [P("SUCS", "MultiNota"), P("AASHTO", "MultiNota"), P("IG", "MultiNota")],
            [P(r.get("SUCS"), "MultiClave"), P(r.get("AASHTO"), "MultiClave"), P(_safe(r.get("IG")), "MultiClave")],
            [P(r.get("Descripción"), "MultiMini"),
             P("Clasificación orientativa cuando faltan P10 y P40.", "MultiMini"),
             P("Índice de grupo AASHTO.", "MultiMini")],
        ], colWidths=[7.25 * cm, 5.75 * cm, 2.8 * cm])
        clasif.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), AZUL_OSCURO),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("BACKGROUND", (0, 1), (-1, 1), AZUL_CLARO),
            ("GRID", (0, 0), (-1, -1), 0.4, GRIS_BORDE),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (0, 0), (-1, 1), "CENTER"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))

        opcion = _safe(r.get("Respuesta entre opciones"), "No registrada")
        estado = _safe(r.get("Estado"))
        ficha = [
            Paragraph(f"3.{idx}. EJERCICIO { _safe(r.get('Ejercicio'), idx) }", styles["MultiSeccion"]),
            td,
            Spacer(1, 5),
            clasif,
            Spacer(1, 4),
            Paragraph(
                f"<b>Respuesta entre las alternativas:</b> {_safe(opcion)}. "
                f"<b>Estado de validación:</b> {_safe(estado)}.",
                styles["MultiCuerpo"],
            ),
        ]
        story += [KeepTogether(ficha), Spacer(1, 6)]
        if idx < len(validos) and idx % 2 == 0:
            story.append(PageBreak())

    if observaciones.strip():
        story += [
            Paragraph("4. OBSERVACIONES GENERALES", styles["MultiSeccion"]),
            Paragraph(_safe(observaciones), styles["MultiCuerpo"]),
        ]

    story += [
        Paragraph("5. CONCLUSIONES", styles["MultiSeccion"]),
        Paragraph(
            f"Se consolidaron {len(validos)} ejercicios en un solo informe técnico. "
            "La lectura automática debe considerarse asistida: todos los valores reconocidos "
            "desde fotografías deben verificarse antes de aceptar la clasificación.",
            styles["MultiCuerpo"],
        ),
        Paragraph(
            "Cuando únicamente se proporcionan P200, P4, LL e IP/NP, la clasificación SUCS "
            "puede resolverse para suelos con suficientes finos; sin embargo, los símbolos W/P "
            "requieren Cu y Cc. En AASHTO, la ausencia de P10 y P40 puede impedir descartar "
            "con certeza los grupos A-1 y A-3.",
            styles["MultiCuerpo"],
        ),
        Paragraph("6. REFERENCIAS", styles["MultiSeccion"]),
        Paragraph(
            "American Association of State Highway and Transportation Officials. (2021). "
            "<i>AASHTO M 145: Standard specification for classification of soils and "
            "soil-aggregate mixtures for highway construction purposes</i>. AASHTO.",
            styles["MultiNota"],
        ),
        Spacer(1, 4),
        Paragraph(
            "ASTM International. (2020). <i>ASTM D2487-17e1: Standard practice for "
            "classification of soils for engineering purposes (Unified Soil Classification System)</i>. "
            "ASTM International.",
            styles["MultiNota"],
        ),
    ]

    doc.build(story, onFirstPage=_encabezado_y_pie, onLaterPages=_encabezado_y_pie)
    return buffer.getvalue()
