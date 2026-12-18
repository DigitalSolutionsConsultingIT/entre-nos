import streamlit as st
from supabase import create_client
from core.config import secret

def get_supabase():
    """Cliente público isolado por sessão Streamlit; sujeito a RLS."""
    if "_supabase_user_client" not in st.session_state:
        url, key = secret("SUPABASE_URL"), secret("SUPABASE_ANON_KEY")
        if not url or not key:
            raise RuntimeError("Configure SUPABASE_URL e SUPABASE_ANON_KEY nos Secrets.")
        st.session_state["_supabase_user_client"] = create_client(url, key)
    return st.session_state["_supabase_user_client"]

def get_admin_supabase():
    """Cliente privilegiado apenas no servidor; nunca devolver ao browser."""
    if "_supabase_admin_client" not in st.session_state:
        url, key = secret("SUPABASE_URL"), secret("SUPABASE_SERVICE_ROLE_KEY")
        if not url or not key:
            raise RuntimeError("Configure SUPABASE_SERVICE_ROLE_KEY nos Secrets para operações privadas do servidor.")
        st.session_state["_supabase_admin_client"] = create_client(url, key)
    return st.session_state["_supabase_admin_client"]
