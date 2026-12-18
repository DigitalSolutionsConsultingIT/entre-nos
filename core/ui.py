from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]

def apply_theme():
    st.markdown("""
    <style>
    :root { --en-forest:#315844; --en-sage:#e9eee5; --en-paper:#f7f6ef; }
    .stApp { background:var(--en-paper); color:#26382f; }
    [data-testid="stSidebar"] { background:var(--en-sage); }
    h1,h2,h3 { color:#294638; font-family:Georgia,serif; }
    .stButton>button { background:#315844; color:white; border:0; border-radius:12px; min-height:2.7rem; }
    .stButton>button:hover { background:#244534; color:white; }
    [data-testid="stMetric"] { background:#e9eee7; padding:14px; border-radius:14px; }
    .en-muted { color:#718075; font-size:.92rem; }
    .en-card { background:#fffefa; border:1px solid #e4e6dc; border-radius:16px; padding:14px; }
    .en-pill { display:inline-block; padding:4px 10px; border-radius:20px; font-size:.8rem; background:#e6eee5; color:#315844; }
    </style>
    """, unsafe_allow_html=True)

def logo():
    p = ROOT/"assets"/"branding"/"logo-entre-nos.svg"
    st.image(str(p), width=300)

def header():
    logo()
    st.caption("Um espaço de escuta, partilha e acolhimento.")

def play_music():
    p = ROOT/"assets"/"audio"/"musica_entre_nos.mp3"
    if p.exists():
        st.audio(str(p), format="audio/mp3", loop=True, autoplay=False)
        st.caption("Ative a música quando desejar. Alguns navegadores bloqueiam reprodução automática.")
    else:
        st.caption("♪ Música ambiente: será disponibilizada quando adicionar o seu ficheiro em assets/audio/musica_entre_nos.mp3.")

def local_image(image_path):
    if not image_path:
        return None
    p = ROOT / image_path
    return str(p) if p.exists() else None
