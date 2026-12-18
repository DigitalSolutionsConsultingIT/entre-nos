import streamlit as st

def show_about():
    st.title("Sobre o Entre Nós")
    st.subheader("Um espaço de escuta, partilha e acolhimento")
    st.write("O Entre Nós é um projeto gratuito de bem-estar e autoajuda. Quer criar um ambiente de respeito, confiança e proximidade, onde seja possível conversar, explorar sentimentos e encontrar novas perspetivas.")
    st.write("Acreditamos na importância de escutar sem julgar, respeitar diferentes crenças e reconhecer que cada pessoa tem o seu próprio caminho.")
    st.markdown("### Os nossos princípios")
    for x in ["Gratuito e sem fins comerciais.","Respeito por todas as pessoas e tradições.","Escuta sem julgamentos e sem pressão.","Autonomia: cada pessoa decide o que faz sentido para si.","Privacidade e cuidado com as conversas."]:
        st.markdown(f"- {x}")
    st.caption("Este espaço é de reflexão e apoio complementar. Não substitui acompanhamento médico, psicológico, jurídico ou serviços de emergência.")
    st.caption("Os consultores apresentados são personagens virtuais. As conversas são geradas por sistemas automatizados; esta informação também está disponível nos perfis.")
