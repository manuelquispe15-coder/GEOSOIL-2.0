import base64
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"


def image_b64(filename: str) -> str:
    path = ASSETS / filename
    if not path.exists():
        return ""
    return base64.b64encode(path.read_bytes()).decode()


def apply_theme(page_title: str, page_icon: str = "⛰️") -> None:
    st.set_page_config(page_title=f"{page_title} | GEOSOIL", page_icon=page_icon, layout="wide", initial_sidebar_state="expanded")
    bg = image_b64("fondo de suelo.jpeg")
    st.markdown(f"""
    <style>
      :root {{ --navy:#102A43; --blue:#176B87; --gold:#F2B134; --sand:#F7F3EA; --ink:#243B53; }}
      .stApp {{ background: linear-gradient(rgba(248,250,252,.96), rgba(248,250,252,.98)), url('data:image/jpeg;base64,{bg}') center/cover fixed; }}
      [data-testid="stSidebar"] {{ background: linear-gradient(180deg,#102A43 0%,#163E59 100%); }}
      [data-testid="stSidebar"] * {{ color:#F8FAFC !important; }}
      [data-testid="stSidebar"] .stButton button {{ background:#F2B134; color:#102A43 !important; border:none; font-weight:800; }}
      .block-container {{ padding-top:1.3rem; padding-bottom:3rem; max-width:1400px; }}
      h1,h2,h3 {{ color:#102A43; letter-spacing:-.02em; }}
      .hero {{ padding:2.5rem; border-radius:24px; color:white; background:linear-gradient(120deg,rgba(16,42,67,.96),rgba(23,107,135,.90)); box-shadow:0 18px 45px rgba(16,42,67,.20); margin-bottom:1.2rem; }}
      .hero h1 {{ color:white; font-size:3rem; margin:0; }} .hero p {{ font-size:1.13rem; max-width:850px; opacity:.94; }}
      .eyebrow {{ text-transform:uppercase; letter-spacing:.16em; font-weight:800; color:#F2B134; font-size:.78rem; }}
      .card {{ background:rgba(255,255,255,.94); border:1px solid #D9E2EC; border-radius:18px; padding:1.25rem; box-shadow:0 10px 25px rgba(16,42,67,.08); min-height:150px; }}
      .card-accent {{ border-top:5px solid #F2B134; }}
      .result {{ border-radius:18px; padding:1.3rem; background:linear-gradient(135deg,#EAF7F8,#FFFFFF); border-left:6px solid #176B87; }}
      div[data-testid="stMetric"] {{ background:white; border:1px solid #D9E2EC; padding:1rem; border-radius:16px; box-shadow:0 7px 18px rgba(16,42,67,.06); }}
      .stButton button, .stDownloadButton button {{ border-radius:12px; min-height:44px; font-weight:750; }}
      .footer {{ text-align:center; color:#627D98; margin-top:2rem; padding-top:1rem; border-top:1px solid #D9E2EC; }}
      .badge {{ display:inline-block; background:#F2B134; color:#102A43; padding:.35rem .7rem; border-radius:999px; font-weight:800; margin-right:.4rem; }}
    </style>
    """, unsafe_allow_html=True)


def sidebar() -> None:
    with st.sidebar:
        st.image(str(ASSETS / "logo de geotecnia.jpeg"), use_container_width=True)
        st.markdown("## GEOSOIL")
        st.caption("Sistema Inteligente para la Clasificación Geotécnica de Suelos mediante los métodos SUCS y AASHTO")
        st.markdown("---")
        st.markdown("**Sistemas incorporados**")
        st.markdown("✓ SUCS  \n✓ AASHTO  \n✓ Granulometría  \n✓ Plasticidad")
        st.markdown("---")
        st.markdown("**Proyecto académico**")
        st.write("Universidad Nacional de San Cristóbal de Huamanga")
        st.write("Ingeniería de Minas")
        st.write("Curso: Geotecnia")
        st.write("Docente: Miguel Prado Arones")
        st.caption("Desarrollado por Manuel Quispe Rojas")


def footer() -> None:
    st.markdown("<div class='footer'>GEOSOIL · Ingeniería aplicada a decisiones más seguras · Ayacucho, Perú</div>", unsafe_allow_html=True)
