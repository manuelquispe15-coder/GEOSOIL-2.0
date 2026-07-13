"""Lectura tolerante de formatos de laboratorio geotécnico en Excel.

El lector trabaja por etiquetas y puede interpretar dos formatos frecuentes:
1) hojas que ya contienen la columna de porcentaje que pasa;
2) hojas que solo contienen masa retenida y peso seco inicial.
"""
from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import dataclass, asdict
from typing import Any

import pandas as pd


@dataclass
class DatosEnsayo:
    proyecto: str = ""
    solicita: str = ""
    progresiva: str = ""
    profundidad: str = ""
    estructura: str = ""
    estrato: str = ""
    muestra: str = ""
    calicata: str = ""
    lugar: str = ""
    fecha: str = ""
    LL: float | None = None
    LP: float | None = None
    IP: float | None = None
    humedad: float | None = None
    peso_seco_inicial: float | None = None
    aberturas: list[float] | None = None
    porcentajes: list[float] | None = None
    tamices: list[str] | None = None
    advertencias: list[str] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _normalizar(valor: Any) -> str:
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return ""
    texto = unicodedata.normalize("NFKD", str(valor))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = texto.upper().replace("º", "°")
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def _numero(valor: Any) -> float | None:
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        if isinstance(valor, float) and math.isnan(valor):
            return None
        return float(valor)
    texto = str(valor).strip().replace("%", "").replace(",", ".")
    m = re.search(r"[-+]?\d+(?:\.\d+)?", texto)
    return float(m.group()) if m else None


def leer_excel(archivo) -> pd.DataFrame | None:
    """Lee .xls/.xlsx sin asumir una fila fija de encabezado."""
    try:
        if hasattr(archivo, "seek"):
            archivo.seek(0)
        return pd.read_excel(archivo, header=None, sheet_name=0)
    except Exception:
        return None


def _valor_cercano(df: pd.DataFrame, fila: int, columna: int, max_salto: int = 6) -> Any:
    """Busca el primer contenido útil a la derecha de una etiqueta."""
    for c in range(columna + 1, min(df.shape[1], columna + max_salto + 1)):
        valor = df.iat[fila, c]
        n = _normalizar(valor)
        if n and n not in {":", "-", "--", "-.-"}:
            return valor
    return None


def buscar_etiqueta(df: pd.DataFrame, aliases: list[str]) -> Any:
    objetivos = {_normalizar(a).replace(".", "") for a in aliases}
    for f in range(df.shape[0]):
        for c in range(df.shape[1]):
            celda = _normalizar(df.iat[f, c]).replace(".", "")
            if celda in objetivos:
                return _valor_cercano(df, f, c)
    return None


def _hallar_columna(df: pd.DataFrame, patrones: list[str], max_filas: int = 80) -> tuple[int, int] | None:
    for f in range(min(df.shape[0], max_filas)):
        for c in range(df.shape[1]):
            txt = _normalizar(df.iat[f, c])
            if any(p in txt for p in patrones):
                return f, c
    return None


def _columna_que_pasa(df: pd.DataFrame) -> tuple[int, int] | None:
    """Detecta específicamente el encabezado QUE PASAN o equivalentes."""
    return _hallar_columna(df, ["QUE PASAN", "% PASA", "PORCENTAJE PASANTE", "% PASANTE"])


def _columna_retenido_gramos(df: pd.DataFrame) -> tuple[int, int] | None:
    """Localiza la columna de masa retenida, evitando columnas porcentuales."""
    pos = _hallar_columna(df, ["MATERIAL RETENIDO", "PESO RETENIDO", "MASA RETENIDA"])
    if not pos:
        return None
    fila, col = pos
    # En formatos con encabezado combinado, MATERIAL RETENIDO está sobre GRS y %.
    # Se selecciona la primera subcolumna cuyo subtítulo sea GRS/GRAMOS.
    for c in range(col, min(df.shape[1], col + 4)):
        textos = " ".join(_normalizar(df.iat[r, c]) for r in range(fila, min(df.shape[0], fila + 3)))
        if "GRS" in textos or "GRAM" in textos:
            return fila, c
    return fila, col


def obtener_granulometria(df: pd.DataFrame, peso_seco_inicial: float | None = None) -> tuple[list[str], list[float], list[float], list[str]]:
    """Obtiene tamices, aberturas y % pasante.

    Si la hoja no presenta porcentajes pasantes, estos se calculan con:
        % pasa = 100 * (peso inicial - retenido acumulado) / peso inicial
    """
    advertencias: list[str] = []
    pos_abertura = _hallar_columna(df, ["ABERTURA"])
    pos_pasa = _columna_que_pasa(df)
    pos_malla = _hallar_columna(df, ["MALLAS", "TAMIZ"])
    pos_retenido = _columna_retenido_gramos(df)

    if not pos_abertura:
        raise ValueError("No se encontró la columna de abertura de tamiz.")

    fila_inicio = max(pos_abertura[0], pos_malla[0] if pos_malla else 0) + 1
    col_abertura = pos_abertura[1]
    col_pasa = pos_pasa[1] if pos_pasa else None
    col_malla = pos_malla[1] if pos_malla else max(0, col_abertura - 1)
    col_retenido = pos_retenido[1] if pos_retenido else None

    filas_validas: list[tuple[str, float, float | None, float | None]] = []
    for f in range(fila_inicio, df.shape[0]):
        etiqueta = _normalizar(df.iat[f, col_malla])
        abertura = _numero(df.iat[f, col_abertura])
        if etiqueta in {"FONDO", "LAVADO", "PAN"}:
            continue
        if abertura is None or abertura <= 0:
            continue
        pasa = _numero(df.iat[f, col_pasa]) if col_pasa is not None and col_pasa < df.shape[1] else None
        retenido = _numero(df.iat[f, col_retenido]) if col_retenido is not None and col_retenido < df.shape[1] else None
        filas_validas.append((str(df.iat[f, col_malla]).strip(), float(abertura), pasa, retenido))

    if len(filas_validas) < 4:
        raise ValueError("Se encontraron menos de cuatro tamices con abertura válida.")

    hay_pasantes = sum(1 for _, _, p, _ in filas_validas if p is not None and 0 <= p <= 100) >= 4
    tamices: list[str] = []
    aberturas: list[float] = []
    porcentajes: list[float] = []

    if hay_pasantes:
        for t, a, p, _ in filas_validas:
            if p is not None and 0 <= p <= 100:
                tamices.append(t)
                aberturas.append(a)
                porcentajes.append(float(p))
    else:
        if peso_seco_inicial is None or peso_seco_inicial <= 0:
            raise ValueError(
                "La hoja no contiene porcentajes pasantes y no se encontró el PESO SECO INICIAL para calcularlos."
            )
        if col_retenido is None:
            raise ValueError(
                "La hoja no contiene porcentajes pasantes ni una columna de MATERIAL RETENIDO en gramos."
            )
        retenido_acumulado = 0.0
        for t, a, _, retenido in filas_validas:
            masa = float(retenido or 0.0)
            if masa < 0:
                raise ValueError("Se encontró una masa retenida negativa.")
            retenido_acumulado += masa
            pasa = 100.0 * (peso_seco_inicial - retenido_acumulado) / peso_seco_inicial
            tamices.append(t)
            aberturas.append(a)
            porcentajes.append(round(max(0.0, min(100.0, pasa)), 4))
        advertencias.append(
            "El porcentaje pasante fue calculado automáticamente a partir del material retenido y el peso seco inicial."
        )
        diferencia = abs(peso_seco_inicial - retenido_acumulado)
        if diferencia / peso_seco_inicial > 0.005:
            advertencias.append(
                f"Balance de masas: quedan {diferencia:.2f} g que corresponden principalmente al material lavado/pasante N.° 200."
            )

    # Orden descendente de abertura y eliminación de duplicados.
    puntos: dict[float, tuple[str, float, float]] = {}
    for t, a, p in zip(tamices, aberturas, porcentajes):
        puntos[round(a, 6)] = (t, a, p)
    ordenados = sorted(puntos.values(), key=lambda x: x[1], reverse=True)
    tamices, aberturas, porcentajes = map(list, zip(*ordenados))

    for i in range(1, len(porcentajes)):
        if porcentajes[i] > porcentajes[i - 1] + 1.0:
            advertencias.append("La serie granulométrica presenta al menos una inversión en el porcentaje pasante.")
            break
    return tamices, aberturas, porcentajes, advertencias


def extraer_datos(df: pd.DataFrame) -> dict[str, Any]:
    """Extrae metadatos, límites de Atterberg y granulometría de formatos variables."""
    d = DatosEnsayo()
    campos = {
        "proyecto": ["PROYECTO"], "solicita": ["SOLICITA", "CLIENTE"],
        "progresiva": ["PROGRESIVA"], "profundidad": ["PROFUNDIDAD"],
        "estructura": ["CAPA O ESTRUCTURA", "ESTRUCTURA", "CAPA", "USO"],
        "estrato": ["ESTRATO"], "muestra": ["MUESTRA", "IDENTIFICACION DE MUESTRA", "CANTERA"],
        "calicata": ["CALICATA", "SONDEO"], "lugar": ["LUGAR", "UBICACION"],
        "fecha": ["FECHA"],
    }
    for campo, aliases in campos.items():
        valor = buscar_etiqueta(df, aliases)
        setattr(d, campo, "" if valor is None else str(valor).strip())

    d.LL = _numero(buscar_etiqueta(df, ["L.L.", "LL", "LIMITE LIQUIDO"]))
    d.LP = _numero(buscar_etiqueta(df, ["L.P.", "LP", "LIMITE PLASTICO"]))
    d.IP = _numero(buscar_etiqueta(df, ["I.P.", "IP", "INDICE DE PLASTICIDAD"]))
    d.humedad = _numero(buscar_etiqueta(df, ["HUMEDAD (%)", "HUMEDAD", "CONTENIDO DE HUMEDAD"]))
    d.peso_seco_inicial = _numero(buscar_etiqueta(df, ["PESO SECO INICIAL", "PESO INICIAL SECO", "MASA SECA INICIAL"]))

    if d.IP is None and d.LL is not None and d.LP is not None:
        d.IP = round(d.LL - d.LP, 2)

    d.tamices, d.aberturas, d.porcentajes, avisos = obtener_granulometria(df, d.peso_seco_inicial)
    d.advertencias = avisos
    faltantes = [k for k in ("LL", "LP", "IP") if getattr(d, k) is None]
    if faltantes:
        d.advertencias.append("No se identificaron: " + ", ".join(faltantes) + ".")
    return d.to_dict()


def buscar_valor(df, texto):
    """Compatibilidad con versiones anteriores."""
    return buscar_etiqueta(df, [texto])
