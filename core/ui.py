from pathlib import Path
import streamlit as st

GREEN = "#315844"
PALE = "#EEF1E8"
CREAM = "#F8F6EF"

def apply_theme():
    st.markdown(f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@500;600;700&display=swap');
    .stApp {{ background: {CREAM}; color:#26352D; }}
    [data-testid="stSidebar"] {{ background: {PALE}; border-right:1px solid #DCE4D8; }}
    h1,h2,h3 {{ font-family:'Playfair Display', Georgia, serif !important; color:{GREEN} !important; }}
    p, label, div {{ font-family:'DM Sans', sans-serif; }}
    .en-kicker {{ color:#6B806E; text-transform:uppercase; letter-spacing:.14em; font-size:.75rem; font-weight:700; }}
    .en-hero {{ padding:2rem 0 1.4rem 0; }}
    .en-title {{ font-family:'Playfair Display',Georgia,serif; font-size:clamp(2.5rem,5vw,4.2rem); color:{GREEN}; line-height:1.04; }}
    .en-subtitle {{ font-family:'Playfair Display',Georgia,serif; color:#3D6049; font-size:1.55rem; }}
    .en-panel {{ background:#F0F2EA; border:1px solid #DDE5D8; border-radius:18px; padding:1.25rem; }}
    .en-small {{ color:#69766C; font-size:.9rem; }}
    .stButton>button {{ background:{GREEN}; color:white; border:0; border-radius:12px; min-height:2.7rem; }}
    .stButton>button:hover {{ background:#244633; color:white; border:0; }}
    [data-testid="stTextInput"] input {{ border-radius:10px; }}
    </style>
    """, unsafe_allow_html=True)

def render_sidebar(user):
    with st.sidebar:
        logo = Path("assets/branding/logo.png")
        if logo.exists():
            st.image(str(logo), width=175)
        else:
            st.markdown("## 🌿 Entre Nós")
        st.caption("Um espaço de escuta, partilha e acolhimento.")
        st.divider()
        options = ["Início", "Consultores", "Sobre o Entre Nós"]
        if user:
            options.insert(1, "A minha conta")
            if st.session_state.get("consultation_id"):
                options.insert(2, "A minha consulta")
        choice = st.radio("Navegação", options, label_visibility="collapsed")
        if user:
            st.caption(f"Conta: {user.get('email','')}")
            if st.button("Terminar sessão", use_container_width=True):
                try:
                    from core.db import get_public_client
                    get_public_client().auth.sign_out()
                except Exception:
                    pass
                for key in ["user", "consultation_id"]:
                    st.session_state.pop(key, None)
                st.rerun()
        return choice

def render_home():
    st.markdown('<div class="en-hero">', unsafe_allow_html=True)
    col1, col2 = st.columns([1.08, .92], gap="large")
    with col1:
        st.markdown('<div class="en-kicker">Um lugar para estar</div>', unsafe_allow_html=True)
        st.markdown('<div class="en-title">Entre Nós 🌿</div>', unsafe_allow_html=True)
        st.markdown('<div class="en-subtitle">Um espaço de escuta, partilha e apoio.</div>', unsafe_allow_html=True)
        st.write("Há momentos em que precisamos de conversar, encontrar uma palavra de conforto ou simplesmente sentir que alguém nos escuta.")
        st.write("O Entre Nós nasceu da vontade de criar um espaço de acolhimento, onde diferentes sensibilidades, experiências de vida e tradições se encontram para proporcionar momentos de reflexão, serenidade e bem-estar.")
        st.markdown("**Acolhimento e partilha, sempre gratuitos.**")
        st.caption("Porque ninguém deveria sentir que tem de pagar para ser escutado.")
        if st.button("Conhecer os consultores", use_container_width=True):
            st.session_state["_go_catalogue"] = True
            st.rerun()
    with col2:
        hero = Path("assets/branding/hero.jpg")
        if hero.exists():
            st.image(str(hero), use_container_width=True)
        else:
            st.markdown('<div class="en-panel" style="min-height:290px;display:flex;align-items:center;justify-content:center;text-align:center;"><div><div style="font-size:4rem;">🌿</div><h3>Um espaço de calma e acolhimento</h3><p class="en-small">Adicionar aqui a imagem principal aprovada.</p></div></div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
    st.divider()
    cols = st.columns(4)
    for col, icon, title, desc in zip(cols, ["♡","❧","✧","♧"], ["Escuta atenta","Apoio e reflexão","Respeito e confiança","Partilha gratuita"], ["Sem julgamentos","Novas perspetivas","Ao teu ritmo","Um espaço para todos"]):
        with col:
            st.markdown(f"<div class='en-panel' style='text-align:center'><div style='font-size:1.8rem;color:{GREEN}'>{icon}</div><b>{title}</b><br><span class='en-small'>{desc}</span></div>", unsafe_allow_html=True)
    st.markdown("### O nosso propósito")
    st.write("Criar um lugar onde cada pessoa possa conversar, refletir e sentir-se acompanhada. Um espaço solidário, sem fins comerciais, construído em torno da escuta, da empatia e do respeito.")

def render_footer():
    st.divider()
    st.caption("Entre Nós · Escuta, partilha e bem-estar · Serviço gratuito")
