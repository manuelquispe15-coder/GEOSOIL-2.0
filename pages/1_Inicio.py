import streamlit as st
from modules.ui import apply_theme, sidebar, footer
apply_theme("Guía rápida", "🧭")
sidebar()
st.markdown("<div class='hero'><div class='eyebrow'>Primeros pasos</div><h1>Guía rápida</h1><p>Conoce el formato de entrada y realiza una demostración sin depender de archivos externos.</p></div>", unsafe_allow_html=True)
st.markdown("## Formato esperado del Excel")
st.info("El sistema busca LL, LP e IP en la hoja y extrae la abertura de tamiz desde la columna C y el porcentaje que pasa desde la columna G.")
col1,col2=st.columns(2)
with col1:
    st.markdown("<div class='card'><h3>Datos de plasticidad</h3><p>Incluye etiquetas <b>LL</b>, <b>LP</b> e <b>IP</b>, con el valor numérico en la celda inmediata derecha.</p></div>", unsafe_allow_html=True)
with col2:
    st.markdown("<div class='card'><h3>Datos granulométricos</h3><p>Registra aberturas en milímetros y porcentajes pasantes entre 0 y 100.</p></div>", unsafe_allow_html=True)

st.markdown("## Objetivo del proyecto")
st.markdown("""
<div class='result'>
<p><b>Desarrollar una herramienta digital de apoyo académico y técnico</b> capaz de procesar hojas de cálculo y fotografías de ejercicios o registros de laboratorio, verificar los datos granulométricos y de plasticidad, calcular D10, D30, D60, Cu y Cc, clasificar el suelo y presentar los resultados mediante gráficas e informes científicos descargables.</p>
<p>El sistema está orientado al aprendizaje, la práctica y la revisión de resultados; la validación final corresponde al estudiante o profesional responsable.</p>
</div>
""", unsafe_allow_html=True)

footer()
