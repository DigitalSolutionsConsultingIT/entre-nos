import streamlit as st
from datetime import datetime, timezone
from core.db import get_user_db
from core.chat_engine import generate_reply
from core.response_scheduler import delay_seconds
from core.ui import local_image


def _utc(value):
    if not value:
        return datetime.now(timezone.utc)
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


@st.fragment(run_every=2)
def _live_chat(db, cid, agent, planned_seconds, started_at):
    try:
        db.rpc("heartbeat_consultation", {"p_consultation_id": cid}).execute()
        consultation = db.table("consultations").select("status").eq("id", cid).single().execute().data
        if consultation["status"] != "active":
            st.info("Esta conversa já terminou. Pode consultar o histórico na sua conta.")
            return
        messages = db.table("messages").select("*").eq("consultation_id", cid).order("created_at").execute().data or []
        elapsed = (datetime.now(timezone.utc) - _utc(started_at)).total_seconds()
        remaining = max(0, int(planned_seconds - elapsed))
        st.metric("Tempo de conversa", f"{remaining // 60:02d}:{remaining % 60:02d}")
        if remaining == 0:
            st.caption("O tempo indicativo terminou. Pode continuar ou terminar quando desejar.")
        for message in messages:
            if message["status"] in ("sent", "failed") and message.get("content"):
                role = "assistant" if message["sender"] == "agent" else "user"
                with st.chat_message(role):
                    st.write(message["content"])
            elif message["sender"] == "agent" and message["status"] in ("pending", "processing"):
                st.caption(f"{agent['name']} está a preparar uma resposta…")
        pending = next((m for m in reversed(messages) if m["sender"] == "agent" and m["status"] == "pending"), None)
        if pending and pending.get("scheduled_for") and _utc(pending["scheduled_for"]) <= datetime.now(timezone.utc):
            claimed_result = db.rpc("claim_due_agent_message", {"p_message_id": pending["id"]}).execute()
            claimed = claimed_result.data
            if isinstance(claimed, list):
                claimed = claimed[0] if claimed else None
            if claimed:
                try:
                    history = [m for m in messages if m["status"] == "sent"]
                    if claimed.get("metadata", {}).get("kind") == "opening":
                        answer = agent.get("opening_message") or "Olá. Seja bem-vindo(a). O que gostaria de partilhar comigo hoje?"
                        generation_ms = 0
                    else:
                        answer, generation_ms = generate_reply(agent, history)
                    db.rpc("complete_agent_message", {
                        "p_message_id": pending["id"],
                        "p_content": answer,
                        "p_generation_ms": generation_ms,
                    }).execute()
                    st.rerun(scope="fragment")
                except Exception as exc:
                    print(f"Entre Nós: erro ao gerar resposta: {type(exc).__name__}: {exc}")
                    db.rpc("fail_agent_message", {"p_message_id": pending["id"]}).execute()
                    st.rerun(scope="fragment")
        pending_exists = any(m["sender"] == "agent" and m["status"] in ("pending", "processing") for m in messages)
        if not pending_exists:
            with st.form(f"chat_form_{cid}", clear_on_submit=True):
                text = st.text_area("A sua mensagem", height=100, max_chars=4000, placeholder="Escreva com tranquilidade…")
                sent = st.form_submit_button("Enviar mensagem", use_container_width=True)
            if sent and text.strip():
                delay = delay_seconds(agent)
                try:
                    db.rpc("enqueue_user_message", {
                        "p_consultation_id": cid,
                        "p_content": text.strip(),
                        "p_delay_seconds": delay,
                    }).execute()
                    st.rerun(scope="fragment")
                except Exception:
                    st.warning("Não foi possível enviar agora. Aguarde um momento e tente novamente.")
        else:
            st.info("Aguarde pela resposta antes de enviar outra mensagem.")
    except Exception:
        st.error("Não foi possível atualizar a conversa. Atualize a página; o histórico fica guardado.")


def _normalise_consultation_id(value):
    """Accept UUID scalar values returned by PostgREST RPC in common shapes."""
    if isinstance(value, dict):
        value = value.get("id") or value.get("start_consultation") or value.get("consultation_id")
    if isinstance(value, (list, tuple)):
        value = value[0] if value else None
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def show_consultation(page_map):
    st.title("A minha consulta")
    user = st.session_state.get("user") or {}
    if not user.get("id"):
        st.info("Entre na sua conta para continuar uma conversa.")
        if st.button("Entrar / Criar conta", type="primary"):
            if "Entrar / Criar conta" in page_map:
                st.switch_page(page_map["Entrar / Criar conta"])
        return

    cid = _normalise_consultation_id(st.session_state.get("consultation_id"))
    if not cid:
        st.info("Ainda não tem uma conversa aberta. Escolha alguém disponível no catálogo ou retome uma conversa na sua conta.")
        if st.button("Ver consultores", type="primary"):
            st.switch_page(page_map["Os nossos consultores"])
        return

    db = get_user_db()
    try:
        # Primeiro confirma a propriedade através da sessão autenticada. Não se
        # confia num ID guardado no browser/estado sem validar o dono da consulta.
        consultation = (
            db.table("consultations")
            .select("id,user_id,agent_id,status,started_at,planned_duration_seconds")
            .eq("id", cid)
            .eq("user_id", user["id"])
            .maybe_single()
            .execute()
            .data
        )
    except Exception as exc:
        print(f"Entre Nós: erro a consultar a conversa {type(exc).__name__}: {exc}")
        st.error("Não foi possível confirmar esta conversa na sua conta. Atualize a página e tente novamente.")
        return

    if not consultation:
        st.warning("Não encontrámos esta conversa na sua conta. Abra o seu histórico e escolha uma conversa ativa.")
        st.session_state.consultation_id = None
        if st.button("Abrir a minha conta", type="primary"):
            st.switch_page(page_map["A minha conta"])
        return

    if consultation.get("status") != "active":
        st.info("Esta conversa já terminou. O histórico continua disponível na sua conta.")
        st.session_state.consultation_id = None
        if st.button("Ver o meu histórico", type="primary"):
            st.switch_page(page_map["A minha conta"])
        return

    try:
        result = db.rpc("get_consultation_agent_config", {
            "p_consultation_id": cid,
        }).execute()
        agent = result.data
        if isinstance(agent, list):
            agent = agent[0] if agent else None
    except Exception as exc:
        print(f"Entre Nós: erro ao carregar configuração do consultor: {type(exc).__name__}: {exc}")
        st.error("Não foi possível carregar a configuração deste consultor. A consulta continua guardada; atualize a página ou tente novamente.")
        return

    if not agent:
        st.error("Não foi possível encontrar o perfil deste consultor. A conversa e o histórico continuam guardados.")
        return

    photo = local_image(agent.get("image_path"))
    photo_col, name_col = st.columns([1, 3], vertical_alignment="center")
    with photo_col:
        if photo:
            st.image(photo, use_container_width=True)
    with name_col:
        st.subheader(agent.get("name", "A sua conversa"))
        st.caption("Um momento de conversa, escuta e reflexão.")
    _live_chat(
        db,
        cid,
        agent,
        int(consultation.get("planned_duration_seconds") or 1200),
        consultation.get("started_at"),
    )
    st.divider()
    if st.button("Terminar conversa", type="secondary", use_container_width=True):
        try:
            db.rpc("close_consultation", {"p_consultation_id": cid}).execute()
            st.session_state.consultation_id = None
            st.switch_page(page_map["A minha conta"])
        except Exception as exc:
            print(f"Entre Nós: erro ao terminar a conversa {type(exc).__name__}: {exc}")
            st.error("Não foi possível terminar a conversa neste momento. Tente novamente.")
