import streamlit as st
from datetime import datetime, timezone
from core.db import get_admin_db
from core.chat_engine import generate_reply
from core.response_scheduler import delay_seconds

def _utc(value):
    return datetime.fromisoformat(value.replace("Z","+00:00"))

@st.fragment(run_every=2)
def _live_chat(db, cid, agent, planned_seconds, started_at):
    admin=get_admin_db()
    try:
        db.rpc("heartbeat_consultation",{"p_consultation_id":cid}).execute()
        c=db.table("consultations").select("status").eq("id",cid).single().execute().data
        if c["status"]!="active":
            st.info("Esta consulta já terminou.")
            return
        msgs=admin.table("messages").select("*").eq("consultation_id",cid).order("created_at").execute().data
        elapsed=(datetime.now(timezone.utc)-_utc(started_at)).total_seconds()
        remaining=max(0,int(planned_seconds-elapsed))
        st.metric("Tempo previsto",f"{remaining//60:02d}:{remaining%60:02d}")
        if remaining==0:
            st.caption("O tempo previsto terminou. A conversa continua até decidir encerrá-la.")
        for m in msgs:
            if m["status"] in ("sent","failed") and m["content"]:
                with st.chat_message("assistant" if m["sender"]=="agent" else "user"):
                    st.write(m["content"])
            elif m["sender"]=="agent" and m["status"] in ("pending","processing"):
                due=m.get("scheduled_for")
                if due:
                    wait=max(0,int((_utc(due)-datetime.now(timezone.utc)).total_seconds()))
                    st.caption(f"{agent['name']} está a preparar uma resposta…")
                    if wait>0: st.caption(f"Tempo aproximado: {wait} segundos.")
        pending=next((m for m in reversed(msgs) if m["sender"]=="agent" and m["status"]=="pending"),None)
        if pending and _utc(pending["scheduled_for"])<=datetime.now(timezone.utc):
            claimed=admin.table("messages").update({"status":"processing"}).eq("id",pending["id"]).eq("status","pending").execute().data
            if claimed:
                try:
                    history=[m for m in msgs if m["status"]=="sent"]
                    if pending.get("metadata",{}).get("kind")=="opening":
                        answer=agent.get("opening_message") or "Olá. Como prefere que lhe chame?"
                        elapsed_ms=0
                    else:
                        answer,elapsed_ms=generate_reply(agent,history)
                    admin.table("messages").update({"content":answer,"status":"sent","sent_at":datetime.now(timezone.utc).isoformat(),"metadata":{"generation_ms":elapsed_ms,"delay_seconds":pending.get("metadata",{}).get("delay_seconds")}}).eq("id",pending["id"]).execute()
                    st.rerun(scope="fragment")
                except Exception as exc:
                    admin.table("messages").update({"status":"failed","content":"Não foi possível preparar esta resposta. Pode enviar novamente a sua mensagem.","metadata":{"error":str(exc)[:300]}}).eq("id",pending["id"]).execute()
                    st.rerun(scope="fragment")
        pending_exists=any(m["sender"]=="agent" and m["status"] in ("pending","processing") for m in msgs)
        if not pending_exists:
            with st.form(f"chat_form_{cid}",clear_on_submit=True):
                text=st.text_area("A sua mensagem",height=90,max_chars=4000,placeholder="Escreva com tranquilidade…")
                sent=st.form_submit_button("Enviar mensagem",use_container_width=True)
            if sent and text.strip():
                delay=delay_seconds(agent)
                try:
                    db.rpc("enqueue_user_message",{"p_consultation_id":cid,"p_content":text.strip(),"p_delay_seconds":delay}).execute()
                    st.rerun(scope="fragment")
                except Exception as exc:
                    st.warning(str(exc))
        else:
            st.info("Aguarde pela resposta antes de enviar outra mensagem.")
    except Exception as exc:
        st.error(f"Não foi possível atualizar a consulta: {exc}")

def show_consultation(db):
    cid=st.session_state.get("consultation_id")
    if not cid:
        st.title("Consulta")
        st.info("Escolha um consultor disponível para iniciar uma conversa.")
        if st.button("Ver consultores"):
            st.session_state.page="Os nossos consultores"; st.rerun()
        return
    try:
        c=db.table("consultations").select("*").eq("id",cid).single().execute().data
        agent=get_admin_db().table("agents").select("*").eq("id",c["agent_id"]).single().execute().data
    except Exception as exc:
        st.error(f"Não foi possível abrir a consulta: {exc}")
        return
    st.title(agent["name"])
    st.caption("Conversa individual · espaço gratuito de escuta e reflexão")
    _live_chat(db,cid,agent,int(c["planned_duration_seconds"]),c["started_at"])
    if st.button("Terminar consulta",type="primary",use_container_width=True):
        try:
            db.rpc("close_consultation",{"p_consultation_id":cid}).execute()
            st.session_state.consultation_id=None
            st.session_state.page="A minha conta"
            st.rerun()
        except Exception as exc:
            st.error(str(exc))
