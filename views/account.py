import streamlit as st


def show_account(db, page_map):
    user = st.session_state.user
    st.title("A minha conta")
    try:
        profile = db.table("profiles").select("display_name,preferred_language,created_at").eq("id", user["id"]).single().execute().data or {}
    except Exception:
        profile = {}
    st.write(f"**Nome:** {profile.get('display_name') or '—'}")
    st.write(f"**Email:** {user.get('email', '—')}")
    st.divider()
    st.subheader("As minhas conversas")
    try:
        consultations = db.table("consultations").select(
            "id,status,started_at,ended_at,agent_id"
        ).eq("user_id", user["id"]).order("started_at", desc=True).limit(50).execute().data or []
        agents = db.table("agents").select("id,name").execute().data or []
        agent_names = {a["id"]: a["name"] for a in agents}
        st.metric("Conversas registadas", len(consultations))
        if not consultations:
            st.info("Ainda não tem conversas no seu histórico. Pode conhecer os consultores e começar quando quiser.")
            return
        for item in consultations:
            with st.container(border=True):
                st.markdown(f"**{agent_names.get(item['agent_id'], 'Conversa')}**")
                st.caption(f"{item['started_at']} · {item['status']}")
                if item["status"] == "active":
                    if st.button("Retomar conversa", key=f"resume_{item['id']}", use_container_width=True):
                        st.session_state.consultation_id = str(item["id"])
                        st.session_state.selected_agent_id = item["agent_id"]
                        st.switch_page(page_map["A minha consulta"])
                with st.expander("Ver histórico da conversa"):
                    try:
                        messages = db.table("messages").select("sender,content,created_at,status").eq("consultation_id", item["id"]).order("created_at").execute().data or []
                        for message in messages:
                            if message.get("status") == "sent" and message.get("content"):
                                who = "Tu" if message["sender"] == "user" else agent_names.get(item["agent_id"], "Consultor")
                                st.markdown(f"**{who}** · {str(message.get('created_at') or '')[:16]}")
                                st.write(message["content"])
                    except Exception:
                        st.info("Não foi possível carregar este histórico neste momento.")
                if item["status"] == "completed":
                    with st.expander("Deixar um depoimento"):
                        rating = st.select_slider("Como foi a experiência?", options=[1, 2, 3, 4, 5], value=5, key=f"rating_{item['id']}")
                        body = st.text_area("A sua partilha", max_chars=1200, key=f"body_{item['id']}")
                        display = st.text_input("Nome a apresentar", value=profile.get("display_name") or "Visitante", key=f"display_{item['id']}")
                        if st.button("Enviar para revisão", key=f"send_{item['id']}"):
                            if len(body.strip()) < 5:
                                st.warning("Escreva pelo menos algumas palavras antes de enviar.")
                            else:
                                try:
                                    db.table("testimonials").insert({
                                        "consultation_id": item["id"],
                                        "user_id": user["id"],
                                        "agent_id": item["agent_id"],
                                        "display_name": display.strip() or "Visitante",
                                        "rating": rating,
                                        "body": body.strip(),
                                    }).execute()
                                    st.success("Obrigado pela partilha. Ficará pendente de revisão antes de ser publicada.")
                                except Exception:
                                    st.warning("Já existe um depoimento para esta conversa ou não foi possível guardar a partilha.")
    except Exception:
        st.error("Não foi possível carregar a sua conta. Confirme as permissões e a estrutura do Supabase.")
