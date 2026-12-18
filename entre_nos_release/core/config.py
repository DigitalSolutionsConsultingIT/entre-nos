import os
import streamlit as st

def secret(name: str, default=None):
    try:
        value = st.secrets.get(name, default)
        if value not in (None, ""):
            return value
    except Exception:
        pass
    return os.getenv(name, default)

def required_secret(name: str) -> str:
    value = secret(name)
    if not value:
        raise RuntimeError(f"Falta configurar {name} em Streamlit → Manage app → Settings → Secrets.")
    return str(value)
