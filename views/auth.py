import streamlit as st
from core.auth import login, register


def show_auth(page_map):
    st.title("A sua conta")
    st.write("Entre para continuar as suas conversas ou crie uma conta gratuita.")
    st.caption("O registo é imediato: não enviamos email de confirmação.")
    tab1, tab2 = st.tabs(["Entrar", "Criar conta"])
    with tab1:
        email = st.text_input("Endereço de email", key="auth_email", placeholder="nome@exemplo.com")
        password = st.text_input("Palavra-passe", type="password", key="auth_password")
        if st.button("Entrar", key="do_login", use_container_width=True, type="primary"):
            if login(email, password):
                st.switch_page(page_map["A minha conta"] if "A minha conta" in page_map else page_map["Início"])
    with tab2:
        name = st.text_input("Como gostaria de ser tratado(a)?", key="new_name", placeholder="O seu nome")
        email_new = st.text_input("Endereço de email", key="new_email", placeholder="nome@exemplo.com")
        password_new = st.text_input("Criar palavra-passe (mínimo 10 caracteres)", type="password", key="new_password")
        password_confirm = st.text_input("Confirmar palavra-passe", type="password", key="new_password_confirm")
        if st.button("Criar conta gratuita", key="do_register", use_container_width=True, type="primary"):
            if password_new != password_confirm:
                st.warning("As palavras-passe não coincidem.")
            elif register(email_new, password_new, name):
                st.switch_page(page_map["A minha conta"] if "A minha conta" in page_map else page_map["Início"])
