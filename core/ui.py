import streamlit as st
def apply_theme():
    st.markdown("""
    <style>
    .stApp {background:#F5F3EC;color:#26382F}
    [data-testid="stSidebar"] {background:#E8EDE5}
    h1,h2,h3 {color:#294438}
    .stButton>button {background:#385B49;color:white;border:0;border-radius:12px}
    .stButton>button:hover {background:#294438;color:white}
    [data-testid="stMetric"] {background:#E9EEE7;padding:14px;border-radius:12px}
    </style>""", unsafe_allow_html=True)
def header():
    st.markdown("# 🌿 Entre Nós")
    st.caption("Um espaço de escuta, acolhimento e reflexão.")
