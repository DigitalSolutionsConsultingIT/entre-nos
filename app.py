import streamlit as st
from core.config import validate_configuration
from core.db import get_public_client
from core.ui import apply_theme, render_sidebar, render_home, render_footer
from views.auth import render_auth
from views.catalogue import render_catalogue
from views.account import render_account
from views.about import render_about
from views.consultation import render_consultation

st.set_page_config(page_title="Entre Nós", page_icon="🌿", layout="wide", initial_sidebar_state="expanded")
apply_theme()

# Validate secrets without displaying their values.
config_errors = validate_configuration()
if config_errors:
    st.error("A configuração da aplicação ainda não está completa.")
    for item in config_errors:
        st.write(f"• {item}")
    st.info("No Streamlit Cloud, abre Manage app → Settings → Secrets. Confirma que SUPABASE_URL contém apenas https://<projeto>.supabase.co, sem /rest/v1/.")
    st.stop()

db = get_public_client()
user = st.session_state.get("user")

page = render_sidebar(user)
if st.session_state.pop("_go_catalogue", False):
    page = "Consultores"
if page == "Início":
    render_home()
    render_auth(db)
elif page == "Consultores":
    render_catalogue(db, authenticated=bool(user))
elif page == "A minha conta":
    if user:
        render_account(db, user)
    else:
        st.info("Entra ou cria uma conta para aceder à tua área pessoal.")
        render_auth(db)
elif page == "Sobre o Entre Nós":
    render_about()
elif page == "A minha consulta":
    if user:
        render_consultation(db, user)
    else:
        st.info("Inicia sessão para aceder à consulta.")
        render_auth(db)

render_footer()
