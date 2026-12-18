import streamlit as st


def show_about():
    st.title("Sobre o Entre Nós")
    st.subheader("Um espaço de escuta, partilha e acolhimento")
    st.write(
        "O Entre Nós nasceu da vontade de criar um lugar gratuito e tranquilo, "
        "onde cada pessoa possa conversar, explorar sentimentos e encontrar novas perspetivas. "
        "É um projeto de bem-estar e autoajuda, sem pagamentos, subscrições ou pressão."
    )
    st.write(
        "As diferentes figuras e formas de conversa presentes no espaço foram pensadas "
        "para acolher estilos, sensibilidades e tradições diversas. Cada perfil tem uma voz "
        "própria e uma maneira particular de abordar os temas."
    )
    st.caption("Os perfis são personagens construídas para representar diferentes estilos de conversa e tradições; as suas histórias são ilustrativas.")
    st.markdown("### Os nossos princípios")
    for item in [
        "Gratuito e sem fins comerciais.",
        "Respeito por todas as pessoas, culturas e tradições.",
        "Escuta sem julgamentos, pressa ou pressão.",
        "Liberdade para aceitar, questionar ou deixar de lado qualquer interpretação.",
        "Privacidade e cuidado com as conversas.",
    ]:
        st.markdown(f"- {item}")
    st.caption("Este espaço é de reflexão e apoio complementar. Não substitui acompanhamento médico, psicológico, jurídico ou serviços de emergência.")
