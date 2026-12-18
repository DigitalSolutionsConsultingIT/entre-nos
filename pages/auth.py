import streamlit as st
from core.auth import login, register

def show_auth():
    st.title("A sua conta")
    tab1,tab2=st.tabs(["Entrar","Criar conta"])
    with tab1:
        email=st.text_input("Endereço de email",key="auth_email")
        password=st.text_input("Palavra-passe",type="password",key="auth_password")
        if st.button("Entrar",key="do_login",use_container_width=True):
            if login(email,password): st.rerun()
    with tab2:
        name=st.text_input("Nome de apresentação",key="new_name")
        username=st.text_input("Nome de utilizador",key="new_username")
        email2=st.text_input("Endereço de email",key="new_email")
        password2=st.text_input("Palavra-passe (mínimo 10 caracteres)",type="password",key="new_password")
        if st.button("Criar conta",key="do_register",use_container_width=True):
            register(email2,password2,name,username)
