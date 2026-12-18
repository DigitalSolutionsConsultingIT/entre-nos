import streamlit as st
from core.db import get_user_db, get_admin_db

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
            st.info("Conta criada. Confirme o endereço de email antes de entrar.")
        return result
    except Exception as exc:
        st.error(f"Não foi possível criar a conta: {exc}")
        return None

def login(identifier, password):
    identifier = (identifier or "").strip()
    if not identifier or not password:
        st.warning("Introduza o nome de utilizador ou email e a palavra-passe.")
        return False
    email = identifier.lower()
    try:
        if "@" not in identifier:
            # Uses the service-role key only on the server to resolve username -> email.
            rows = get_admin_db().table("profiles").select("email").ilike("username", identifier).limit(1).execute().data
            if not rows or not rows[0].get("email"):
                st.error("Nome de utilizador não encontrado. Confirme os dados ou experimente o email usado no registo.")
                return False
            email = rows[0]["email"].strip().lower()
        db = get_user_db()
        result = db.auth.sign_in_with_password({"email": email, "password": password})
        st.session_state.user = {"id": result.user.id, "email": result.user.email}
        st.session_state.access_token = result.session.access_token
        st.session_state.refresh_token = result.session.refresh_token
        return True
    except Exception as exc:
        msg = str(exc).lower()
        if "email not confirmed" in msg or "not confirmed" in msg:
            st.error("O email ainda não foi confirmado. Abre a mensagem de confirmação enviada pelo Supabase e valida a conta.")
        else:
            st.error("Não foi possível entrar. Confirma o nome de utilizador/email e a palavra-passe.")
        return False

def logout():
    try:
        get_user_db().auth.sign_out()
    except Exception:
        pass
    for key in ("user", "access_token", "refresh_token", "consultation_id", "user_db"):
        st.session_state.pop(key, None)
