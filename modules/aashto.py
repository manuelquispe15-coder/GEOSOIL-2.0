def clasificar_aashto(pasa200, LL, IP, pasa10=None, pasa40=None):
    """Clasificación AASHTO M 145 (materiales inorgánicos)."""
    F, LL, IP = float(pasa200), float(LL), float(IP)
    p10 = 100.0 if pasa10 is None else float(pasa10)
    p40 = 100.0 if pasa40 is None else float(pasa40)

    if F <= 35:
        if p10 <= 50 and p40 <= 30 and F <= 15 and IP <= 6:
            return "A-1-a", "Fragmentos de roca, grava y arena; comportamiento excelente a bueno"
        if p40 <= 50 and F <= 25 and IP <= 6:
            return "A-1-b", "Material granular; comportamiento excelente a bueno"
        if p40 > 50 and F <= 10 and IP == 0:
            return "A-3", "Arena fina; comportamiento excelente a bueno"
        if LL <= 40 and IP <= 10: return "A-2-4", "Material granular con finos limosos"
        if LL > 40 and IP <= 10: return "A-2-5", "Material granular con finos limosos de LL alto"
        if LL <= 40 and IP > 10: return "A-2-6", "Material granular con finos arcillosos"
        return "A-2-7", "Material granular con finos arcillosos de LL alto"

    if LL <= 40 and IP <= 10: return "A-4", "Suelo limoso; comportamiento regular a pobre"
    if LL > 40 and IP <= 10: return "A-5", "Suelo limoso elástico; comportamiento regular a pobre"
    if LL <= 40 and IP > 10: return "A-6", "Suelo arcilloso; comportamiento regular a pobre"
    sub = "A-7-5" if IP <= LL - 30 else "A-7-6"
    return sub, "Suelo arcilloso de alta plasticidad; comportamiento regular a pobre"


def calcular_gi(pasa200, LL, IP):
    F, LL, IP = float(pasa200), float(LL), float(IP)
    a = min(max(F - 35, 0), 40)
    b = min(max(F - 15, 0), 40)
    c = min(max(LL - 40, 0), 20)
    d = min(max(IP - 10, 0), 20)
    return max(0, round(a * (0.2 + 0.005 * c) + 0.01 * b * d))
