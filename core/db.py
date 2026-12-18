import streamlit as st
from supabase import create_client
from core.config import required_secret, secret


def get_user_db():
    if "user_db" not in st.session_state:
        st.session_state.user_db = create_client(
            required_secret("SUPABASE_URL"), required_secret("SUPABASE_ANON_KEY")
        )
    return st.session_state.user_db


def set_user_session(access_token, refresh_token):
    db = get_user_db()
    db.auth.set_session(access_token, refresh_token)
    return db


def get_admin_db():
    """Servidor apenas: aceita a chave privada atual ou a antiga service-role."""
    if "admin_db" not in st.session_state:
        key = (secret("SUPABASE_SECRET_KEY") or secret("SUPABASE_SERVICE_ROLE_KEY")
               or secret("SUPABASE_SECRET"))
        if not key:
            raise RuntimeError(
                "Falta SUPABASE_SECRET_KEY (ou SUPABASE_SERVICE_ROLE_KEY) nos Secrets do Streamlit."
            )
        st.session_state.admin_db = create_client(required_secret("SUPABASE_URL"), str(key))
    return st.session_state.admin_db


def reset_user_db():
    st.session_state.pop("user_db", None)
    st.session_state.pop("admin_db", None)
