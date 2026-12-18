import streamlit as st
from datetime import datetime


def _date_label(value):
    if not value:
        return "Data não disponível"
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt.astimezone().strftime("%d/%m/%Y · %H:%M")
    except Exception:
        return str(value)[:16].replace("T", " · ")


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
    st.subheader("As minhas consultas")
    try:
        consultations = db.table("consultations").select(
            "id,status,started_at,ended_at,agent_id"
        ).eq("user_id", user["id"]).order("started_at", desc=True).limit(50).execute().data or []
        agents = db.table("agents").select("id,name").execute().data or []
        agent_names = {a["id"]: a["name"] for a in agents}
        st.metric("Consultas registadas", len(consultations))
        if not consultations:
            st.info("Ainda não tem consultas. Conheça os consultores e comece quando quiser.")
            return
        for item in consultations:
            with st.container(border=True):
                st.markdown(f"**{agent_names.get(item['agent_id'], 'Consultor')}**")
                st.caption(_date_label(item.get("started_at")))
                if item["status"] == "active":
                    if st.button("Abrir consulta", key=f"resume_{item['id']}", use_container_width=True):
                        st.session_state.consultation_id = str(item["id"])
                        st.session_state.selected_agent_id = item["agent_id"]
                        st.switch_page(page_map["A minha consulta"])
                with st.expander("Ver conversa"):
                    try:
                        messages = db.table("messages").select("sender,content,created_at,status").eq("consultation_id", item["id"]).order("created_at").execute().data or []
                        for message in messages:
                            if message.get("status") == "sent" and message.get("content"):
                                who = "Tu" if message["sender"] == "user" else agent_names.get(item["agent_id"], "Consultor")
                                st.markdown(f"**{who}** · {_date_label(message.get('created_at'))}")
                                st.write(message["content"])
                    except Exception:
                        st.info("Não foi possível carregar esta conversa neste momento.")
                if item["status"] == "completed":
                    try:
                        existing = db.table("testimonials").select("id").eq("consultation_id", item["id"]).limit(1).execute().data or []
                        decision = db.table("consultations").select("feedback_decision_at,feedback_skipped_at").eq("id", item["id"]).maybe_single().execute().data or {}
                    except Exception:
                        existing, decision = [], {}
                    if existing:
                        st.caption("Depoimento publicado.")
                    elif decision.get("feedback_skipped_at") or decision.get("feedback_decision_at"):
                        st.caption("Consulta concluída.")
                    else:
                        st.caption("Consulta concluída. A opção de depoimento foi apresentada no final da conversa.")
    except Exception as exc:
        print(f"Entre Nós: erro na conta: {type(exc).__name__}: {exc}")
        st.error("Não foi possível carregar a sua conta neste momento.")
