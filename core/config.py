import os
import streamlit as st

def secret(name, default=None):
    try:
        value = st.secrets.get(name, default)
        if value is not None:
            return str(value).strip()
    except Exception:
        pass
    return os.getenv(name, default)

def validate_configuration():
    errors = []
    required = ["SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY", "GROQ_API_KEY"]
    for key in required:
        if not secret(key):
            errors.append(f"Falta configurar {key}.")
    url = secret("SUPABASE_URL", "")
    if url and ("/rest/v1" in url or url.endswith("/")):
        errors.append("SUPABASE_URL deve ser apenas o URL base, por exemplo https://abcxyz.supabase.co — sem /rest/v1/ e sem barra final.")
    return errors
