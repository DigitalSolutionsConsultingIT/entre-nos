import streamlit as st
from core.auth import login, register, logout
from core.db import get_supabase
from core.ui import apply_theme, header
from pages.catalogue import show_catalogue
from pages.account import show_account
from pages.consultation import show_consultation

st.set_page_config(page_title="Entre Nós", page_icon="🌿", layout="wide")
apply_theme()
db = get_supabase()
st.session_state.setdefault("consultation_id", None)

header()
if not st.session_state.get("user"):
    st.markdown("### Um espaço de escuta, acolhimento e reflexão")
    st.caption("Entre Nós reúne personagens virtuais de diferentes tradições simbólicas. As conversas são geradas por inteligência artificial.")
    tab1, tab2 = st.tabs(["Entrar", "Criar conta"])
    with tab1:
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Palavra-passe", type="password", key="login_password")
        if st.button("Entrar", use_container_width=True):
            user = login(db, email, password)
            if user:
                st.session_state.user = user
                st.rerun()
    with tab2:
        name = st.text_input("Nome", key="reg_name")
        username = st.text_input("Nome de utilizador", key="reg_username")
        email2 = st.text_input("Email", key="reg_email")
        password2 = st.text_input("Palavra-passe", type="password", key="reg_password")
        if st.button("Criar conta", use_container_width=True):
            user = register(db, email2, password2, name, username)
            if user:
                st.success("Conta criada. Verifique o email, caso a confirmação esteja ativa.")
    st.divider()
    show_catalogue(db, public=True)
else:
    with st.sidebar:
        st.write(f"Olá, {st.session_state.user.get('email','')}")
        page = st.radio("Navegação", ["Consultores", "A minha conta", "Consulta"])
        if st.button("Terminar sessão"):
            logout(db)
            st.rerun()
    if page == "Consultores":
        show_catalogue(db, public=False)
    elif page == "A minha conta":
        show_account(db)
    else:
        show_consultation(db)
