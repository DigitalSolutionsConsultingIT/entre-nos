import streamlit as st
from core.db import get_user_db


def register(email: str, password: str, display_name: str):
    email = (email or "").strip().lower()
    display_name = (display_name or "").strip()
    if not email or not display_name or not password:
        st.warning("Preencha o nome, o email e a palavra-passe.")
        return False
    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
        st.warning("Introduza um endereço de email válido.")
        return False
    if len(password) < 10:
        st.warning("A palavra-passe deve ter pelo menos 10 caracteres.")
        return False
    try:
        result = get_user_db().auth.sign_up({
            "email": email,
            "password": password,
            "options": {"data": {"display_name": display_name}},
        })
        if result.session:
            st.session_state.user = {"id": result.user.id, "email": result.user.email}
            st.session_state.access_token = result.session.access_token
            st.session_state.refresh_token = result.session.refresh_token
            st.success("A sua conta foi criada. Bem-vindo(a) ao Entre Nós.")
            return True
        st.warning(
            "O Supabase ainda está a exigir confirmação por email. No painel do Supabase, "
            "desative a confirmação de email em Authentication → Providers → Email e volte a tentar."
        )
        return False
    except Exception as exc:
        msg = str(exc).lower()
        if "already registered" in msg or "already exists" in msg:
            st.error("Já existe uma conta com este email. Experimente entrar.")
        else:
            st.error("Não foi possível criar a conta. Confirme os dados e tente novamente.")
        return False


def login(email: str, password: str):
    email = (email or "").strip().lower()
    if not email or not password:
        st.warning("Introduza o email e a palavra-passe.")
        return False
    if "@" not in email:
        st.warning("O acesso é feito com o endereço de email utilizado no registo.")
        return False
    try:
        result = get_user_db().auth.sign_in_with_password({"email": email, "password": password})
        st.session_state.user = {"id": result.user.id, "email": result.user.email}
        st.session_state.access_token = result.session.access_token
        st.session_state.refresh_token = result.session.refresh_token
        return True
    except Exception as exc:
        msg = str(exc).lower()
        if "email not confirmed" in msg or "not confirmed" in msg:
            st.error(
                "Esta conta ainda está marcada como não confirmada no Supabase. "
                "Desative a confirmação de email e, para esta conta já existente, confirme-a uma vez em Authentication → Users."
            )
        else:
            st.error("Não foi possível entrar. Verifique o email e a palavra-passe.")
        return False


def logout():
    try:
        get_user_db().auth.sign_out()
    except Exception:
        pass
    for key in ("user", "access_token", "refresh_token", "consultation_id", "user_db", "admin_db"):
        st.session_state.pop(key, None)
