import streamlit as st
from supabase import create_client
from core.config import secret

def get_public_client():
    # Keep one client per Streamlit browser session.
    if "_en_public_db" not in st.session_state:
        st.session_state["_en_public_db"] = create_client(secret("SUPABASE_URL"), secret("SUPABASE_ANON_KEY"))
    return st.session_state["_en_public_db"]

def get_admin_client():
    # Server-side only. Never return this client to browser JavaScript or expose its key.
    if "_en_admin_db" not in st.session_state:
        st.session_state["_en_admin_db"] = create_client(secret("SUPABASE_URL"), secret("SUPABASE_SERVICE_ROLE_KEY"))
    return st.session_state["_en_admin_db"]

def current_user_id():
    user = st.session_state.get("user") or {}
    return user.get("id")
