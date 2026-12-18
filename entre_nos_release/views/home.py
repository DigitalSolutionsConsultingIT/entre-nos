import streamlit as st


def show_home(db, logged_in, page_map):
    left, right = st.columns([1.25, 1])
    with left:
        st.title("Entre Nós")
        st.subheader("Um lugar para conversar, sem pressa.")
        st.write(
            "Há momentos em que tudo o que precisamos é de um espaço tranquilo para falar, "
            "organizar pensamentos e olhar para a vida com outra perspetiva."
        )
        st.write(
            "O Entre Nós é um projeto gratuito de escuta, partilha e bem-estar. "
            "Encontra diferentes formas de conversa, tradições e caminhos de reflexão, "
            "sempre ao teu ritmo e sem julgamentos."
        )
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Conhecer os consultores", use_container_width=True, type="primary"):
                st.switch_page(page_map["Os nossos consultores"])
        with c2:
            if st.button("Ler depoimentos", use_container_width=True):
                st.switch_page(page_map["Depoimentos"])
    with right:
        st.image("assets/branding/logo-entre-nos.svg", use_container_width=True)
        st.caption("Escuta · Partilha · Acolhimento")
    st.divider()
    st.markdown("### Um espaço simples, gratuito e próximo")
    a, b, c = st.columns(3)
    a.markdown("**🤍 Conversar**\n\nPartilhe o que lhe vai na alma, sem pressa e sem julgamentos.")
    b.markdown("**🌿 Refletir**\n\nExplore diferentes perspetivas, símbolos e tradições.")
    c.markdown("**🕊️ Encontrar serenidade**\n\nLeve consigo uma ideia, uma pergunta ou um pequeno passo para o dia.")
    st.divider()
    st.markdown("### Algumas pessoas com quem pode conversar")
    from views.catalogue import show_catalogue
    show_catalogue(db, logged_in=logged_in, page_map=page_map, compact=True, limit=3)
