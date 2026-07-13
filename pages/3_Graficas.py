import streamlit as st

from modules.ui import apply_theme, sidebar, footer
from modules.graficas import curva_granulometrica
from modules.plasticidad import carta_plasticidad

apply_theme("Gráficas", "📊")
sidebar()
st.markdown(
    "<div class='hero'><div class='eyebrow'>Visualización técnica</div>"
    "<h1>Gráficas geotécnicas</h1>"
    "<p>Explora los gráficos generados a partir del último análisis realizado.</p></div>",
    unsafe_allow_html=True,
)

r = st.session_state.get("resultado")
if not r:
    st.warning("Aún no hay resultados. Ejecuta primero un análisis en Clasificación.")
else:
    if r.get("analisis_rapido"):
        st.info(
            "El ejercicio rápido solo proporciona P200, P4, LL e IP/NP. "
            "Por ello no es posible construir una curva granulométrica completa ni calcular D10, D30, D60, Cu y Cc."
        )
        c1, c2 = st.columns([2, 1])
        with c1:
            st.markdown("### Carta de plasticidad")
            st.pyplot(carta_plasticidad(r["LL"], r["IP"]), use_container_width=True)
        with c2:
            st.markdown("### Datos del ejercicio")
            st.metric("Pasa N.° 4", f"{r['pasa4']:.1f} %")
            st.metric("Pasa N.° 200", f"{r['pasa200']:.1f} %")
            st.metric("SUCS", r["SUCS"])
            st.metric("AASHTO", r["AASHTO"])
    else:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("### Curva granulométrica")
            st.pyplot(
                curva_granulometrica(r["aberturas"], r["porcentaje"]),
                use_container_width=True,
            )
        with c2:
            st.markdown("### Carta de plasticidad")
            st.pyplot(carta_plasticidad(r["LL"], r["IP"]), use_container_width=True)
        st.info(
            "La curva representa la distribución de tamaños; la carta ubica el comportamiento plástico de la fracción fina."
        )

footer()
