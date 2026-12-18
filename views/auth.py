import streamlit as st
from core.auth import login, register

def show_auth():
    st.title("A sua conta")
    tab1,tab2=st.tabs(["Entrar","Criar conta"])
    with tab1:
        identifier=st.text_input("Nome de utilizador ou email",key="auth_identifier",placeholder="Ex.: leonelpatricio")
        password=st.text_input("Palavra-passe",type="password",key="auth_password")
        if st.button("Entrar",key="do_login",use_container_width=True):
            if login(identifier,password): st.rerun()
    with tab2:
        name=st.text_input("Nome de apresentação",key="new_name")
        username=st.text_input("Nome de utilizador",key="new_username")
        email=st.text_input("Email",key="new_email",placeholder="nome@exemplo.com")
        password2=st.text_input("Criar palavra-passe (mínimo 10 caracteres)",type="password",key="new_password")
        if st.button("Criar conta",key="do_register",use_container_width=True):
            register(email,password2,name,username)
