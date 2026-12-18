import streamlit as st
def login(db, email, password):
    try:
        result = db.auth.sign_in_with_password({"email": email, "password": password})
        return {"id": result.user.id, "email": result.user.email, "access_token": result.session.access_token}
    except Exception as exc:
        st.error(f"Não foi possível iniciar sessão: {exc}")
        return None
def register(db, email, password, name, username):
    if not all([email, password, name, username]):
        st.warning("Preencha todos os campos.")
        return None
    try:
        result = db.auth.sign_up({"email": email, "password": password,
            "options": {"data": {"display_name": name, "username": username}}})
        if result.user:
            st.success("Registo submetido.")
            return {"id": result.user.id, "email": result.user.email}
    except Exception as exc:
        st.error(f"Não foi possível criar a conta: {exc}")
    return None
def logout(db):
    try: db.auth.sign_out()
    finally: st.session_state.pop("user", None)
