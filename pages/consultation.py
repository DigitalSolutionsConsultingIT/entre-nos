import streamlit as st
from datetime import datetime, timezone
from core.response_scheduler import response_due_at
from core.chat_engine import generate_reply
from core.db import get_admin_supabase

def show_consultation(db):
    cid=st.session_state.get("consultation_id")
    if not cid:
        st.info("Escolha um consultor para iniciar uma consulta.")
        return
    try:
        c=db.table("consultations").select("*").eq("id",cid).single().execute().data
        # Private prompts are read only on the Streamlit server using the service-role key.
        admin = get_admin_supabase()
        agent=admin.table("agents").select("*").eq("id",c["agent_id"]).single().execute().data
        msgs=admin.table("messages").select("*").eq("consultation_id",cid).order("created_at").execute().data
    except Exception as exc:
        st.error(f"Não foi possível abrir a consulta: {exc}")
        return
    st.subheader(agent["name"])
    st.caption("Personagem virtual — conversa gerada por inteligência artificial.")
    elapsed=(datetime.now(timezone.utc)-datetime.fromisoformat(c["started_at"].replace("Z","+00:00"))).total_seconds()
    remaining=max(0,int(c["planned_duration_seconds"]-elapsed))
    st.metric("Tempo previsto",f"{remaining//60:02d}:{remaining%60:02d}")
    st.caption("Quando o tempo previsto terminar, a consulta continua até a pessoa a encerrar.")
    for m in msgs:
        with st.chat_message("assistant" if m["sender"]=="agent" else "user"):
            st.write(m["content"])
    pending=[m for m in msgs if m["sender"]=="agent" and m["status"]=="pending"]
    if not msgs:
        due,delay=response_due_at(agent,initial=True)
        admin.table("messages").insert({"consultation_id":cid,"sender":"agent","content":"A preparar a primeira mensagem…","status":"pending","scheduled_for":due.isoformat(),"metadata":{"delay":delay}}).execute()
        st.info("O consultor está a preparar a mensagem de boas-vindas. Atualize a página dentro de alguns segundos.")
    elif pending:
        due=datetime.fromisoformat(pending[-1]["scheduled_for"].replace("Z","+00:00"))
        if datetime.now(timezone.utc)>=due:
            try:
                history=[m for m in msgs if m["status"]=="sent"]
                if not history:
                    answer = agent.get("opening_message") or "Olá, seja bem-vindo. Como prefere que lhe chame?"
                    ms = 0
                else:
                    answer,ms=generate_reply(agent,history)
                admin.table("messages").update({"content":answer,"status":"sent","sent_at":datetime.now(timezone.utc).isoformat(),"metadata":{"generation_ms":ms}}).eq("id",pending[-1]["id"]).execute()
                st.rerun()
            except Exception as exc: st.error(f"Erro ao gerar resposta: {exc}")
        else:
            st.info(f"Resposta prevista em breve. Aguarde e atualize a página. (aprox. {max(1,int((due-datetime.now(timezone.utc)).total_seconds()))} s)")
    user_text=st.chat_input("Escreva a sua mensagem")
    if user_text:
        admin.table("messages").insert({"consultation_id":cid,"sender":"user","content":user_text,"status":"sent","sent_at":datetime.now(timezone.utc).isoformat()}).execute()
        due,delay=response_due_at(agent)
        admin.table("messages").insert({"consultation_id":cid,"sender":"agent","content":"A preparar resposta…","status":"pending","scheduled_for":due.isoformat(),"metadata":{"delay":delay}}).execute()
        db.rpc("heartbeat_consultation",{"p_consultation_id":cid}).execute()
        st.rerun()
    if st.button("Terminar consulta",type="primary"):
        db.rpc("close_consultation",{"p_consultation_id":cid}).execute()
        st.session_state.consultation_id=None
        st.success("Consulta terminada.")
        st.rerun()
