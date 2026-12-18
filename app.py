import streamlit as st
from core.db import get_user_db
from core.ui import apply_theme, play_music
from core.auth import logout
from views.home import show_home
from views.catalogue import show_catalogue
from views.testimonials import show_testimonials
from views.about import show_about
from views.auth import show_auth
from views.account import show_account
from views.consultation import show_consultation
from views.profile import show_profile

st.set_page_config(
    page_title="Entre Nós | Escuta, partilha e acolhimento",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_theme()
st.session_state.setdefault("consultation_id", None)
st.session_state.page_map = {}

try:
    db = get_user_db()
    if st.session_state.get("access_token") and st.session_state.get("refresh_token"):
        try:
            db.auth.set_session(st.session_state.access_token, st.session_state.refresh_token)
        except Exception:
            for key in ("user", "access_token", "refresh_token", "consultation_id"):
                st.session_state.pop(key, None)
            st.session_state.pop("user_db", None)
            st.rerun()
except Exception as exc:
    st.error("Não foi possível estabelecer ligação à base de dados. Confirme as configurações privadas do Streamlit.")
    st.stop()

user = st.session_state.get("user")

# A navegação explícita substitui também qualquer antiga pasta pages/ que ainda
# possa existir no repositório GitHub. Assim, os nomes técnicos não aparecem.
page_map = {}
page_map["Início"] = st.Page(lambda: show_home(db, bool(user), page_map), title="Início", icon="🏡", url_path="inicio", default=True)
page_map["Os nossos consultores"] = st.Page(lambda: show_catalogue(db, bool(user), page_map=page_map), title="Os nossos consultores", icon="🌿", url_path="consultores")
page_map["Perfil do consultor"] = st.Page(lambda: show_profile(db, page_map), title="Perfil do consultor", url_path="perfil-consultor")
page_map["Depoimentos"] = st.Page(lambda: show_testimonials(db), title="Depoimentos", icon="💬", url_path="depoimentos")
page_map["Sobre o Entre Nós"] = st.Page(show_about, title="Sobre o Entre Nós", icon="🤍", url_path="sobre")
if user:
    page_map["A minha conta"] = st.Page(lambda: show_account(db, page_map), title="A minha conta", icon="👤", url_path="conta")
    page_map["A minha consulta"] = st.Page(lambda: show_consultation(page_map), title="A minha consulta", icon="🕊️", url_path="consulta")
else:
    page_map["Entrar / Criar conta"] = st.Page(lambda: show_auth(page_map), title="Entrar / Criar conta", icon="🔑", url_path="entrar")

st.session_state.page_map = page_map
selected_page = st.navigation(list(page_map.values()), position="sidebar")
with st.sidebar:
    st.divider()
    st.image("assets/branding/logo-entre-nos.svg", use_container_width=True)
    st.caption("Um espaço de escuta, partilha e acolhimento.")
    st.divider()
    play_music()
    if user:
        st.divider()
        st.caption(f"Sessão iniciada: {user.get('email', '')}")
        if st.button("Terminar sessão", use_container_width=True):
            logout()
            st.switch_page(page_map["Início"])

selected_page.run()
