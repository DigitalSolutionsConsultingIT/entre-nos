import streamlit as st
from views.catalogue import show_catalogue

def show_home(db, logged_in):
    st.title("Um lugar para conversar, sem pressa.")
    st.subheader("Escuta, partilha e acolhimento")
    st.write("O Entre Nós é um espaço gratuito de bem-estar e autoajuda, criado para conversar, explorar sentimentos e olhar para diferentes momentos da vida com serenidade.")
    st.write("Aqui encontra diferentes personagens e tradições de reflexão. Escolha com quem gostaria de conversar e avance ao seu ritmo.")
    c1,c2=st.columns([1,1])
    with c1:
        if st.button("Conhecer os consultores",use_container_width=True):
            st.session_state.page="Os nossos consultores"; st.rerun()
    with c2:
        if st.button("Ler depoimentos",use_container_width=True):
            st.session_state.page="Depoimentos"; st.rerun()
    st.divider()
    show_catalogue(db, logged_in=logged_in, compact=True)
