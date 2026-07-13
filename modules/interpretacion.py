def interpretar_suelo(codigo, descripcion, cu, cc):
    return f"""### Interpretación geotécnica\nEl suelo fue clasificado como **{codigo} ({descripcion})** según SUCS. Presenta **Cu = {cu}** y **Cc = {cc}**. Esta información permite describir su distribución granulométrica y orientar evaluaciones preliminares para subrasantes, rellenos, cimentaciones y obras mineras. La decisión final debe complementarse con ensayos de resistencia, compactación y condiciones de campo."""

def interpretar_granulometria(cu, cc):
    if cu is None or cc is None: return "No fue posible interpretar la gradación."
    t1="buena amplitud de tamaños" if cu>=6 else "distribución relativamente uniforme de tamaños"
    t2="curvatura dentro del rango recomendado" if 1<=cc<=3 else "curvatura fuera del rango recomendado"
    return f"El material presenta {t1} y una {t2}."
