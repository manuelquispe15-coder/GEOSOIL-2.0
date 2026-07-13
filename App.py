import streamlit as st
from modules.ui import apply_theme, sidebar, footer, ASSETS

apply_theme("Inicio", "⛰️")
sidebar()

st.markdown("""
<div class="hero">
  <div class="eyebrow">Geotecnia + automatización</div>
  <h1>GEOSOIL</h1>
  <p>Transformamos resultados de laboratorio en una clasificación clara, visual y útil para proyectos de minería, carreteras y cimentaciones.</p>
  <span class="badge">SUCS</span><span class="badge">AASHTO</span><span class="badge">Análisis gráfico</span>
</div>
""", unsafe_allow_html=True)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Sistemas", "2", "SUCS + AASHTO")
c2.metric("Gráficas", "2", "Granulometría + plasticidad")
c3.metric("Procesamiento", "Automático", "Desde Excel")
c4.metric("Resultado", "Integral", "Código + interpretación")

st.markdown("## ¿Qué hace diferente a GEOSOIL?")
a, b, c = st.columns(3)
with a:
    st.markdown("<div class='card card-accent'><h3>⚡ Ahorra tiempo</h3><p>Lee datos de laboratorio y calcula D10, D30, D60, Cu y Cc en segundos.</p></div>", unsafe_allow_html=True)
with b:
    st.markdown("<div class='card card-accent'><h3>🧠 Explica resultados</h3><p>No solo entrega un código: traduce la clasificación a una interpretación geotécnica comprensible.</p></div>", unsafe_allow_html=True)
with c:
    st.markdown("<div class='card card-accent'><h3>📊 Comunica mejor</h3><p>Presenta curvas y parámetros en un tablero visual diseñado para exposición académica.</p></div>", unsafe_allow_html=True)

st.markdown("## Flujo de trabajo")
steps = st.columns(4)
for col, title, text in zip(steps,["1. Cargar","2. Analizar","3. Clasificar","4. Reportar"],["Importa el Excel o usa el modo demostración.","Calcula parámetros granulométricos.","Aplica SUCS y AASHTO.","Resume e interpreta los resultados."]):
    with col:
        st.markdown(f"<div class='card'><h3>{title}</h3><p>{text}</p></div>", unsafe_allow_html=True)

st.markdown("## Aplicaciones")
x, y = st.columns([1.25, 1])
with x:
    st.image(str(ASSETS / "baner de ingenieria.jpeg"), use_container_width=True)
with y:
    st.markdown("""
<div class='result'>
<h3>Una herramienta pensada para ingeniería</h3>
<p><b>Minería:</b> evaluación preliminar de materiales y estabilidad.</p>
<p><b>Carreteras:</b> selección de subrasantes y materiales de pavimento.</p>
<p><b>Cimentaciones:</b> comprensión inicial del comportamiento del suelo.</p>
<p><b>Laboratorio:</b> reducción de errores de cálculo y presentación uniforme.</p>
</div>
""", unsafe_allow_html=True)
footer()
