import streamlit as st
from core.db import get_user_db

def register(email, password, display_name, username):
    if not all([email.strip(), password, display_name.strip(), username.strip()]):
        st.warning("Preencha todos os campos.")
        return None
    if len(password) < 10:
        st.warning("Escolha uma palavra-passe com pelo menos 10 caracteres.")
        return None
    db = get_user_db()
    try:
        result = db.auth.sign_up({
            "email": email.strip().lower(),
            "password": password,
            "options": {"data": {"display_name": display_name.strip(), "username": username.strip()}}
        })
        if result.session:
            st.session_state.user = {"id": result.user.id, "email": result.user.email}
            st.session_state.access_token = result.session.access_token
            st.session_state.refresh_token = result.session.refresh_token
            st.success("Conta criada com sucesso.")
        else:
            st.info("O registo foi recebido. Confirme o endereço de email para poder entrar.")
        return result
    except Exception as exc:
        st.error(f"Não foi possível criar a conta: {exc}")
        return None

def login(email, password):
    db = get_user_db()
    try:
        result = db.auth.sign_in_with_password({"email": email.strip().lower(), "password": password})
        st.session_state.user = {"id": result.user.id, "email": result.user.email}
        st.session_state.access_token = result.session.access_token
        st.session_state.refresh_token = result.session.refresh_token
        return True
    except Exception:
        st.error("Não foi possível entrar. Confirme o email e a palavra-passe.")
        return False

def logout():
    try:
        get_user_db().auth.sign_out()
    except Exception:
        pass
    for key in ("user", "access_token", "refresh_token", "consultation_id", "user_db"):
        st.session_state.pop(key, None)
