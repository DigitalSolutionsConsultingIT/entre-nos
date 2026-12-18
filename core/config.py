import streamlit as st
def secret(name, default=None):
    try:
        return st.secrets[name]
    except Exception:
        import os
        return os.getenv(name, default)
