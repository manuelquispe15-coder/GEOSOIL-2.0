import numpy as np


def interpolar_d(aberturas, porcentajes, objetivo):
    pares = sorted([(float(a), float(p)) for a, p in zip(aberturas, porcentajes) if float(a) > 0], key=lambda x: x[1])
    for i in range(len(pares) - 1):
        x1, y1 = pares[i]; x2, y2 = pares[i + 1]
        if y1 <= objetivo <= y2 and y2 != y1:
            lx = np.log10(x1) + (objetivo - y1) * (np.log10(x2) - np.log10(x1)) / (y2 - y1)
            return round(float(10 ** lx), 4)
    return None


def interpolar_porcentaje(aberturas, porcentajes, abertura_objetivo):
    pares = sorted([(float(a), float(p)) for a, p in zip(aberturas, porcentajes) if float(a) > 0], key=lambda x: x[0])
    x = float(abertura_objetivo)
    for i in range(len(pares) - 1):
        x1, y1 = pares[i]; x2, y2 = pares[i + 1]
        if x1 <= x <= x2 and x1 > 0 and x2 > 0:
            if x1 == x2: return round(y1, 2)
            y = y1 + (np.log10(x) - np.log10(x1)) * (y2 - y1) / (np.log10(x2) - np.log10(x1))
            return round(float(y), 2)
    # Si el tamiz estandar no aparece exactamente, admite el punto experimental
    # mas cercano dentro de una tolerancia del 10 % en abertura.
    if pares:
        cercano = min(pares, key=lambda par: abs(par[0] - x))
        if abs(cercano[0] - x) / x <= 0.10:
            return round(cercano[1], 2)
    return None


def calcular_cu(d10, d60):
    return None if d10 in (None, 0) or d60 is None else round(d60 / d10, 2)


def calcular_cc(d10, d30, d60):
    return None if d10 in (None, 0) or d60 in (None, 0) or d30 is None else round((d30 ** 2) / (d10 * d60), 2)
