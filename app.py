import streamlit as st
from core.db import get_user_db, get_admin_db
from core.ui import apply_theme, header, play_music
from core.auth import logout
from views.home import show_home
from views.catalogue import show_catalogue
from views.testimonials import show_testimonials
from views.about import show_about
from views.auth import show_auth
from views.account import show_account
from views.consultation import show_consultation

st.set_page_config(page_title="Entre Nós",page_icon="🌿",layout="wide",initial_sidebar_state="expanded")
apply_theme()
st.session_state.setdefault("page","Início")
st.session_state.setdefault("consultation_id",None)

try:
    db=get_user_db()
    # Restore a login held by this Streamlit session.
    if st.session_state.get("access_token") and st.session_state.get("refresh_token"):
        db.auth.set_session(st.session_state.access_token,st.session_state.refresh_token)
except Exception as exc:
    st.error(str(exc))
    st.stop()

user=st.session_state.get("user")
with st.sidebar:
    st.image("assets/branding/logo-entre-nos.svg",use_container_width=True)
    st.caption("Um espaço de escuta, partilha e acolhimento.")
    st.divider()
    nav=["Início","Os nossos consultores","Depoimentos","Sobre o Entre Nós"]
    if user:
        nav += ["A minha conta","Consulta"]
    else:
        nav += ["Entrar / Criar conta"]
    current=st.session_state.page if st.session_state.page in nav else "Início"
    st.session_state.page=st.radio("Navegação",nav,index=nav.index(current),label_visibility="collapsed")
    st.divider()
    play_music()
    if user:
        st.caption(f"Olá, {user.get('email','')}")
        if st.button("Terminar sessão",use_container_width=True):
            logout(); st.session_state.page="Início"; st.rerun()

page=st.session_state.page
if page=="Início": show_home(db,bool(user))
elif page=="Os nossos consultores": show_catalogue(db,bool(user))
elif page=="Depoimentos": show_testimonials(db)
elif page=="Sobre o Entre Nós": show_about()
elif page=="Entrar / Criar conta": show_auth()
elif page=="A minha conta" and user: show_account(db)
elif page=="Consulta" and user: show_consultation(db)
else:
    st.info("Entre na sua conta para aceder a esta área.")
    if st.button("Entrar"): st.session_state.page="Entrar / Criar conta"; st.rerun()
