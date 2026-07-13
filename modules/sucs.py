def _tipo_finos(LL, IP):
    linea_a = 0.73 * (LL - 20)
    if 4 <= IP <= 7 and LL < 50 and IP >= linea_a:
        return "CL-ML", "limoso-arcillosos de baja plasticidad"
    return ("C", "arcillosos") if IP >= linea_a and IP >= 4 else ("M", "limosos")


def clasificar_sucs(pasa200, LL, IP, Cu, Cc, pasa4=None):
    """Clasificación SUCS basada en ASTM D2487 para suelos inorgánicos."""
    pasa200, LL, IP = float(pasa200), float(LL), float(IP)
    if pasa200 >= 50:
        linea_a = 0.73 * (LL - 20)
        if 4 <= IP <= 7 and LL < 50 and IP >= linea_a:
            return "CL-ML", "Limo arcilloso de baja plasticidad"
        prefijo = "C" if IP >= linea_a and IP >= 4 else "M"
        sufijo = "L" if LL < 50 else "H"
        nombres = {
            "CL": "Arcilla inorgánica de baja plasticidad",
            "ML": "Limo inorgánico de baja plasticidad",
            "CH": "Arcilla inorgánica de alta plasticidad",
            "MH": "Limo inorgánico de alta plasticidad",
        }
        codigo = prefijo + sufijo
        return codigo, nombres[codigo]

    if pasa4 is None:
        pasa4 = 50.0
    grava = max(0.0, 100.0 - float(pasa4))
    arena = max(0.0, float(pasa4) - pasa200)
    base = "G" if grava >= arena else "S"
    nombre_base = "Grava" if base == "G" else "Arena"

    gradacion_disponible = Cu is not None and Cc is not None
    bien = gradacion_disponible and ((Cu >= 4 if base == "G" else Cu >= 6) and 1 <= Cc <= 3)
    grad = "W" if bien else "P"
    desc_grad = "bien gradada" if bien else "mal gradada"

    if pasa200 < 5:
        if not gradacion_disponible:
            return f"{base}?", f"{nombre_base} limpia; faltan D10, D30 y D60 para definir W o P"
        return base + grad, f"{nombre_base} {desc_grad}"

    finos, desc_finos = _tipo_finos(LL, IP)
    if pasa200 < 12:
        if not gradacion_disponible:
            if finos == "CL-ML":
                return (
                    f"{base}W-{base}M/{base}C o {base}P-{base}M/{base}C",
                    f"{nombre_base} con 5-12 % de finos fronterizos; faltan Cu y Cc para definir la gradación",
                )
            return (
                f"{base}W-{base}{finos} o {base}P-{base}{finos}",
                f"{nombre_base} con 5-12 % de finos {desc_finos}; faltan Cu y Cc para definir W o P",
            )
        if finos == "CL-ML":
            return f"{base}{grad}-{base}M/{base}C", f"{nombre_base} {desc_grad} con finos fronterizos CL-ML"
        return f"{base}{grad}-{base}{finos}", f"{nombre_base} {desc_grad} con finos {desc_finos}"

    # Más de 12 % de finos: la gradación W/P ya no forma parte del símbolo.
    if finos == "CL-ML":
        return f"{base}M-{base}C", f"{nombre_base} con finos limoso-arcillosos de baja plasticidad"
    return f"{base}{finos}", f"{nombre_base} con finos {desc_finos}"


def clasificar_sucs_resumido(pasa200, pasa4, LL, IP, no_plastico=False):
    """Clasifica ejercicios que solo entregan P200, P4, LL e IP/NP.

    Devuelve una clasificación completa cuando esos datos son suficientes y una
    clasificación condicionada cuando faltan Cu y Cc para decidir W/P.
    """
    F = float(pasa200)
    P4 = float(pasa4)
    LL = float(LL)
    IP = 0.0 if no_plastico else float(IP)

    errores = []
    if not (0 <= F <= 100 and 0 <= P4 <= 100 and 0 <= LL <= 100 and 0 <= IP <= 100):
        errores.append("Todos los valores deben estar entre 0 y 100")
    if P4 < F:
        errores.append("P4 debe ser mayor o igual que P200")
    if not no_plastico and IP > LL:
        errores.append("IP no puede ser mayor que LL; verifica la fotografía")

    grava = max(0.0, 100.0 - P4)
    arena = max(0.0, P4 - F)
    linea_a = 0.73 * (LL - 20)

    codigo, descripcion = clasificar_sucs(F, LL, IP, None, None, P4)
    completa = " o " not in codigo and "?" not in codigo and "/" not in codigo

    return {
        "codigo": codigo,
        "descripcion": descripcion,
        "completa": completa,
        "errores": errores,
        "grava": round(grava, 2),
        "arena": round(arena, 2),
        "finos": round(F, 2),
        "linea_a": round(linea_a, 2),
        "posicion": "encima" if IP >= linea_a and IP >= 4 else "debajo",
        "base": "G" if grava >= arena else "S",
    }
