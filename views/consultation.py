import random
from datetime import datetime, timezone
import streamlit as st
from core.db import get_admin_client
from core.chat_engine import generate_reply

def render_consultation(db, user):
    cid = st.session_state.get("consultation_id")
    if not cid:
        st.info("Escolhe primeiro um consultor no catálogo.")
        return
    admin = get_admin_client()
    try:
        consultation = db.table("consultations").select("*").eq("id",cid).eq("user_id",user["id"]).single().execute().data
        agent = admin.table("agents").select("*").eq("id",consultation["agent_id"]).single().execute().data
        messages = admin.table("messages").select("*").eq("consultation_id",cid).order("created_at").execute().data or []
    except Exception as exc:
        st.error(f"Não foi possível abrir a consulta: {exc}")
        return
    st.title(agent["name"])
    st.caption("Um espaço de conversa e reflexão. Partilha apenas aquilo com que te sentes confortável.")
    started = datetime.fromisoformat(consultation["started_at"].replace("Z","+00:00"))
    elapsed = (datetime.now(timezone.utc)-started).total_seconds()
    remaining = max(0, int(consultation["planned_duration_seconds"]-elapsed))
    st.metric("Tempo de consulta", f"{remaining//60:02d}:{remaining%60:02d}")
    if remaining == 0:
        st.info("O tempo previsto terminou. Podes continuar até decidires terminar a consulta.")
    for msg in messages:
        if msg.get("status") != "sent": continue
        with st.chat_message("assistant" if msg["sender"]=="agent" else "user"):
            st.write(msg["content"])
    # First greeting: schedule it a few seconds after the consultation opens.
    if not messages:
        from datetime import timedelta
        due = datetime.now(timezone.utc) + timedelta(seconds=int(agent.get("initial_message_delay_seconds", 3)))
        admin.table("messages").insert({
            "consultation_id": cid, "sender": "agent", "content": "",
            "status": "pending", "scheduled_for": due.isoformat(),
            "metadata": {"delay_seconds": int(agent.get("initial_message_delay_seconds", 3)), "kind": "opening"}
        }).execute()
        st.info("A conversa está a começar. A primeira mensagem será apresentada dentro de instantes.")
        st.rerun()

    pending = next((m for m in reversed(messages) if m.get("sender")=="agent" and m.get("status")=="pending"), None)
    if pending:
        scheduled = datetime.fromisoformat(pending["scheduled_for"].replace("Z","+00:00"))
        seconds = max(0, int((scheduled-datetime.now(timezone.utc)).total_seconds()))
        if seconds == 0:
            try:
                history = [m for m in messages if m.get("status")=="sent"]
                if pending.get("metadata", {}).get("kind") == "opening" and agent.get("opening_message"):
                    answer, duration_ms = agent["opening_message"], 0
                else:
                    answer, duration_ms = generate_reply(agent, history)
                admin.table("messages").update({"content":answer,"status":"sent","sent_at":datetime.now(timezone.utc).isoformat(),"metadata":{"generation_ms":duration_ms}}).eq("id",pending["id"]).execute()
                st.rerun()
            except Exception as exc:
                st.error(f"Não foi possível gerar a resposta: {exc}")
        else:
            st.info(f"A resposta está a ser preparada. Tempo estimado: {seconds} segundos.")
    else:
        prompt = st.chat_input("Escreve a tua mensagem")
        if prompt:
            admin.table("messages").insert({"consultation_id":cid,"sender":"user","content":prompt,"status":"sent","sent_at":datetime.now(timezone.utc).isoformat()}).execute()
            delay = random.randint(int(agent.get("min_response_delay_seconds",50)),int(agent.get("max_response_delay_seconds",150)))
            due = datetime.now(timezone.utc).timestamp()+delay
            from datetime import timedelta
            scheduled = datetime.fromtimestamp(due,timezone.utc).isoformat()
            admin.table("messages").insert({"consultation_id":cid,"sender":"agent","content":"","status":"pending","scheduled_for":scheduled,"metadata":{"delay_seconds":delay}}).execute()
            db.rpc("heartbeat_consultation",{"p_consultation_id":cid}).execute()
            st.rerun()
    st.divider()
    if st.button("Terminar consulta", type="primary"):
        db.rpc("close_consultation",{"p_consultation_id":cid}).execute()
        st.session_state.pop("consultation_id",None)
        st.success("Consulta terminada.")
        st.rerun()
