import streamlit as st
from supabase import create_client
from core.config import required_secret

def get_user_db():
    if "user_db" not in st.session_state:
        st.session_state.user_db = create_client(required_secret("SUPABASE_URL"), required_secret("SUPABASE_ANON_KEY"))
    return st.session_state.user_db

def set_user_session(access_token, refresh_token):
    db = get_user_db()
    db.auth.set_session(access_token, refresh_token)
    return db

def get_admin_db():
    # Server-only. Never send this client or key to browser-side code.
    if "admin_db" not in st.session_state:
        st.session_state.admin_db = create_client(required_secret("SUPABASE_URL"), required_secret("SUPABASE_SERVICE_ROLE_KEY"))
    return st.session_state.admin_db

def reset_user_db():
    st.session_state.pop("user_db", None)
