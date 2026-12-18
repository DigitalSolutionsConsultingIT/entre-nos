import streamlit as st
from datetime import datetime, timezone
from core.db import get_user_db
from core.chat_engine import generate_reply
from core.response_scheduler import delay_seconds
from core.ui import local_image


def _utc(value):
    if not value:
        return datetime.now(timezone.utc)
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def _normalise(value):
    if isinstance(value, dict):
        value = value.get("id") or value.get("start_consultation") or value.get("consultation_id")
    if isinstance(value, (list, tuple)):
        value = value[0] if value else None
    return str(value).strip() if value is not None else None


@st.fragment(run_every=2)
def _live_chat(db, cid, agent, started_at):
    """Chat em turnos: mostra mensagens, gera resposta pendente e mantém a caixa visível."""
    try:
        db.rpc("heartbeat_consultation", {"p_consultation_id": cid}).execute()
        consultation = (db.table("consultations").select("status")
                        .eq("id", cid).single().execute().data)
        if not consultation or consultation.get("status") != "active":
            st.info("Esta conversa já terminou. Pode consultar o histórico na sua conta.")
            return

        messages = (db.table("messages").select("*")
                    .eq("consultation_id", cid).order("created_at").execute().data or [])
        elapsed = max(0, int((datetime.now(timezone.utc) - _utc(started_at)).total_seconds()))
        st.metric("Tempo de conversa", f"{elapsed // 60:02d}:{elapsed % 60:02d}")

        st.markdown("#### Conversa")
        for message in messages:
            if message.get("status") not in ("sent", "failed"):
                continue
            content = (message.get("content") or "").strip()
            if not content:
                continue
            role = "assistant" if message.get("sender") == "agent" else "user"
            with st.chat_message(role, avatar="🌿" if role == "assistant" else "🙂"):
                st.write(content)

        pending = next((m for m in reversed(messages)
                        if m.get("sender") == "agent" and m.get("status") in ("pending", "processing")), None)
        if pending:
            st.info(f"{agent.get('name', 'O consultor')} está a preparar a resposta…")
            if pending.get("status") == "pending" and pending.get("scheduled_for"):
                due = _utc(pending["scheduled_for"])
                if due <= datetime.now(timezone.utc):
                    claimed = db.rpc("claim_due_agent_message", {"p_message_id": pending["id"]}).execute().data
                    if isinstance(claimed, list):
                        claimed = claimed[0] if claimed else None
                    if claimed:
                        try:
                            history = [m for m in messages if m.get("status") == "sent"]
                            kind = (claimed.get("metadata") or {}).get("kind")
                            if kind == "opening":
                                answer = (agent.get("opening_message") or
                                          "Olá, seja bem-vindo(a). O que gostaria de partilhar comigo hoje?")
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
                            print(f"Entre Nós: falha a gerar/gravar resposta ({type(exc).__name__}): {exc}")
                            db.rpc("fail_agent_message", {"p_message_id": pending["id"]}).execute()
                            st.rerun(scope="fragment")

        # A caixa permanece visível; fica temporariamente bloqueada enquanto o consultor responde.
        with st.form(f"chat_form_{cid}", clear_on_submit=True):
            text = st.text_area(
                "A sua mensagem", height=105, max_chars=4000,
                placeholder="Escreva aqui a sua mensagem…",
                disabled=bool(pending),
            )
            sent = st.form_submit_button(
                "Aguarde a resposta…" if pending else "Enviar mensagem",
                use_container_width=True, disabled=bool(pending),
            )
        if sent and text and text.strip():
            try:
                db.rpc("enqueue_user_message", {
                    "p_consultation_id": cid,
                    "p_content": text.strip(),
                    "p_delay_seconds": delay_seconds(agent),
                }).execute()
                st.rerun(scope="fragment")
            except Exception as exc:
                print(f"Entre Nós: erro ao enviar mensagem ({type(exc).__name__}): {exc}")
                st.error("Não foi possível enviar a mensagem. Tente novamente.")
    except Exception as exc:
        # O detalhe fica nos logs do servidor; não escondemos a causa durante o diagnóstico.
        print(f"Entre Nós: erro no ciclo do chat ({type(exc).__name__}): {exc}")
        st.error("Não foi possível atualizar a conversa neste momento. As mensagens já guardadas não foram apagadas.")


def show_consultation(page_map):
    st.title("A minha consulta")
    user = st.session_state.get("user") or {}
    if not user.get("id"):
        st.info("Entre na sua conta para iniciar uma conversa.")
        if st.button("Entrar / Criar conta", type="primary"):
            st.switch_page(page_map["Entrar / Criar conta"])
        return

    cid = _normalise(st.session_state.get("consultation_id"))
    if not cid:
        st.info("Ainda não tem uma conversa aberta. Escolha um consultor para começar.")
        if st.button("Ver consultores", type="primary"):
            st.switch_page(page_map["Os nossos consultores"])
        return

    db = get_user_db()
    try:
        consultation = (db.table("consultations")
                        .select("id,user_id,agent_id,status,started_at,planned_duration_seconds")
                        .eq("id", cid).eq("user_id", user["id"])
                        .maybe_single().execute().data)
    except Exception as exc:
        print(f"Entre Nós: erro a validar consulta ({type(exc).__name__}): {exc}")
        st.error("Não foi possível confirmar a consulta. Atualize a página e tente novamente.")
        return

    if not consultation or consultation.get("status") != "active":
        st.info("Esta consulta já terminou. As mensagens permanecem no histórico. Para conversar novamente, escolha um consultor e inicie uma nova consulta.")
        st.session_state.consultation_id = None
        if st.button("Escolher consultor", type="primary"):
            st.switch_page(page_map["Os nossos consultores"])
        return

    try:
        agent = db.rpc("get_consultation_agent_config", {"p_consultation_id": cid}).execute().data
        if isinstance(agent, list):
            agent = agent[0] if agent else None
        if not agent:
            raise RuntimeError("A função get_consultation_agent_config não devolveu o perfil.")
    except Exception as exc:
        print(f"Entre Nós: erro ao carregar configuração do consultor ({type(exc).__name__}): {exc}")
        st.error("Não foi possível carregar as configurações deste consultor. A consulta continua guardada.")
        return

    photo = local_image(agent.get("image_path"))
    c1, c2 = st.columns([1, 3], vertical_alignment="center")
    with c1:
        if photo:
            st.image(photo, use_container_width=True)
    with c2:
        st.subheader(agent.get("name", "O seu consultor"))
        st.caption("A sua conversa privada · pode escrever com tranquilidade.")

    _live_chat(db, cid, agent, consultation.get("started_at"))
    st.divider()
    if st.button("Terminar conversa", type="secondary", use_container_width=True):
        try:
            db.rpc("close_consultation", {"p_consultation_id": cid}).execute()
            st.session_state.consultation_id = None
            st.success("A consulta foi terminada e guardada no seu histórico.")
            st.rerun()
        except Exception as exc:
            print(f"Entre Nós: erro ao terminar consulta ({type(exc).__name__}): {exc}")
            st.error("Não foi possível terminar a consulta neste momento. Tente novamente.")
