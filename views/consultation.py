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


def _show_feedback(db, cid, agent_name):
    st.success(f"A conversa com {agent_name} foi concluída e ficou guardada.")
    st.subheader("Gostaria de deixar um depoimento?")
    st.caption("A sua partilha é opcional. Se escolher saltar, não voltará a aparecer para esta consulta.")
    with st.form(f"feedback_form_{cid}"):
        rating = st.select_slider("Classificação", options=[1, 2, 3, 4, 5], value=5)
        body = st.text_area("O seu comentário", max_chars=1200, placeholder="Partilhe a sua experiência…")
        display = st.text_input("Nome a apresentar", value=(st.session_state.get("user") or {}).get("display_name") or "Visitante")
        c1, c2 = st.columns(2)
        with c1:
            publish = st.form_submit_button("Publicar depoimento", type="primary", use_container_width=True)
        with c2:
            skip = st.form_submit_button("Saltar", use_container_width=True)
    if publish:
        if len((body or "").strip()) < 5:
            st.warning("Escreva pelo menos cinco caracteres ou escolha Saltar.")
            return
        try:
            db.rpc("publish_consultation_testimonial", {
                "p_consultation_id": cid,
                "p_rating": int(rating),
                "p_body": body.strip(),
                "p_display_name": (display or "Visitante").strip() or "Visitante",
            }).execute()
            st.session_state.pop("feedback_consultation_id", None)
            st.success("Depoimento publicado. Já está visível no perfil do consultor e na página Depoimentos.")
            st.rerun()
        except Exception as exc:
            print(f"Entre Nós: erro a publicar depoimento ({type(exc).__name__}): {exc}")
            st.error("Não foi possível publicar o depoimento. A consulta continua guardada.")
    if skip:
        try:
            db.rpc("skip_consultation_testimonial", {"p_consultation_id": cid}).execute()
            st.session_state.pop("feedback_consultation_id", None)
            st.info("Sem problema. A consulta ficou guardada sem depoimento.")
            st.rerun()
        except Exception as exc:
            print(f"Entre Nós: erro ao registar opção Saltar ({type(exc).__name__}): {exc}")
            st.error("Não foi possível guardar a opção. Tente novamente.")


@st.fragment(run_every=1)
def _live_chat(db, cid, agent, started_at):
    """Renderiza o chat em todos os ciclos; falhas de heartbeat nunca escondem a caixa de escrita."""
    # Heartbeat isolado: se falhar, não pode impedir a conversa de aparecer.
    try:
        db.rpc("heartbeat_consultation", {"p_consultation_id": cid}).execute()
    except Exception as exc:
        print(f"Entre Nós: heartbeat falhou ({type(exc).__name__}): {exc}")

    try:
        consultation = (db.table("consultations").select("status")
                        .eq("id", cid).single().execute().data)
        if not consultation or consultation.get("status") != "active":
            st.info("Esta conversa já terminou. Consulte o histórico na sua conta.")
            return
    except Exception as exc:
        print(f"Entre Nós: estado da consulta indisponível ({type(exc).__name__}): {exc}")
        st.warning("Não foi possível atualizar o estado neste instante. Pode continuar a escrever; as mensagens já guardadas permanecem.")

    elapsed = max(0, int((datetime.now(timezone.utc) - _utc(started_at)).total_seconds()))
    st.metric("Tempo de conversa", f"{elapsed // 60:02d}:{elapsed % 60:02d}")
    st.markdown("#### Conversa")

    messages = []
    try:
        messages = (db.table("messages").select("id,sender,content,status,scheduled_for,metadata,created_at")
                    .eq("consultation_id", cid).order("created_at").execute().data or [])
    except Exception as exc:
        print(f"Entre Nós: leitura de mensagens falhou ({type(exc).__name__}): {exc}")
        st.warning("Não foi possível atualizar as mensagens agora. A caixa de escrita continua disponível.")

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
        st.info(f"{agent.get('name', 'O consultor')} está a preparar uma resposta…")
        due = _utc(pending.get("scheduled_for")) if pending.get("scheduled_for") else datetime.now(timezone.utc)
        # Recupera também respostas que ficaram presas em processing após um rerun/reinício.
        stale_processing = pending.get("status") == "processing" and (datetime.now(timezone.utc) - _utc(pending.get("created_at"))).total_seconds() > 45
        if due <= datetime.now(timezone.utc) or stale_processing:
            try:
                claimed = db.rpc("claim_due_agent_message", {"p_message_id": pending["id"]}).execute().data
                if isinstance(claimed, list):
                    claimed = claimed[0] if claimed else None
                if not isinstance(claimed, dict):
                    raise RuntimeError("A base de dados não confirmou a reserva da resposta pendente.")
                history = [m for m in messages if m.get("status") == "sent"]
                kind = (claimed.get("metadata") or {}).get("kind")
                claimed_id = claimed.get("id") or pending["id"]
                if kind == "opening":
                    # A primeira mensagem é criada pela IA usando o prompt privado
                    # e a personalidade específica desta personagem.
                    answer, generation_ms = generate_reply(agent, history, opening=True)
                else:
                    answer, generation_ms = generate_reply(agent, history)
                completed = db.rpc("complete_agent_message", {
                    "p_message_id": claimed_id, "p_content": answer,
                    "p_generation_ms": generation_ms,
                }).execute().data
                if completed is not True:
                    raise RuntimeError("A IA gerou texto, mas a base de dados não o confirmou como enviado.")
                st.rerun(scope="fragment")
            except Exception as exc:
                import os
                safe_detail = str(exc)
                exposed_key = os.environ.get("GROQ_API_KEY", "")
                if exposed_key:
                    safe_detail = safe_detail.replace(exposed_key, "[chave ocultada]")
                print(f"Entre Nós: erro ao preparar resposta ({type(exc).__name__}): {safe_detail}")
                try:
                    db.rpc("fail_agent_message", {"p_message_id": pending["id"]}).execute()
                except Exception as fail_exc:
                    print(f"Entre Nós: não foi possível marcar resposta falhada ({type(fail_exc).__name__}): {fail_exc}")
                st.error("A resposta da IA falhou. O detalhe técnico está abaixo para identificar a causa, sem mostrar a chave de acesso.")
                with st.expander("Ver detalhe técnico do erro"):
                    st.code(f"{type(exc).__name__}: {safe_detail}")

    # Caixa sempre renderizada. Enquanto há resposta pendente pode escrever, mas o envio aguarda o turno.
    with st.form(f"chat_form_{cid}", clear_on_submit=True):
        text = st.text_area("A sua mensagem", height=110, max_chars=4000,
                            placeholder="Escreva aqui a sua mensagem…")
        sent = st.form_submit_button("Enviar mensagem", use_container_width=True,
                                     disabled=bool(pending))
    if pending:
        st.caption("Assim que o consultor terminar a resposta, poderá enviar a próxima mensagem.")
    if sent and text and text.strip():
        try:
            db.rpc("enqueue_user_message", {
                "p_consultation_id": cid, "p_content": text.strip(),
                "p_delay_seconds": delay_seconds(agent),
            }).execute()
            st.rerun(scope="fragment")
        except Exception as exc:
            print(f"Entre Nós: erro ao enviar mensagem ({type(exc).__name__}): {exc}")
            st.error("Não foi possível enviar esta mensagem. A consulta continua aberta; tente novamente.")


def show_consultation(page_map):
    st.title("A minha consulta")
    user = st.session_state.get("user") or {}
    db = get_user_db()

    feedback_cid = st.session_state.get("feedback_consultation_id")
    if feedback_cid:
        try:
            row = (db.table("consultations").select("agent_id,agents(name)")
                   .eq("id", feedback_cid).eq("user_id", user.get("id")).single().execute().data or {})
            agent_name = (row.get("agents") or {}).get("name", "o consultor")
        except Exception:
            agent_name = "o consultor"
        _show_feedback(db, feedback_cid, agent_name)
        return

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

    try:
        consultation = (db.table("consultations")
                        .select("id,user_id,agent_id,status,started_at,planned_duration_seconds")
                        .eq("id", cid).eq("user_id", user["id"])
                        .maybe_single().execute().data)
    except Exception as exc:
        print(f"Entre Nós: erro a validar consulta ({type(exc).__name__}): {exc}")
        st.error("Não foi possível confirmar esta consulta. Atualize a página e tente novamente.")
        return

    if not consultation or consultation.get("status") != "active":
        st.session_state.consultation_id = None
        st.info("Esta consulta já terminou. Pode iniciar uma nova conversa através do perfil de qualquer consultor.")
        return

    try:
        agent = db.rpc("get_consultation_agent_config", {"p_consultation_id": cid}).execute().data
        if isinstance(agent, list):
            agent = agent[0] if agent else None
        if not agent:
            raise RuntimeError("A função não devolveu a configuração do consultor.")
    except Exception as exc:
        print(f"Entre Nós: erro ao carregar consultor ({type(exc).__name__}): {exc}")
        st.error("Não foi possível carregar o consultor. A consulta e as mensagens continuam guardadas.")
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
    if st.button("Terminar conversa", type="primary", use_container_width=True):
        try:
            db.rpc("close_consultation", {"p_consultation_id": cid}).execute()
            st.session_state.consultation_id = None
            st.session_state.feedback_consultation_id = cid
            st.rerun()
        except Exception as exc:
            print(f"Entre Nós: erro ao terminar consulta ({type(exc).__name__}): {exc}")
            st.error("Não foi possível terminar a consulta neste momento. Tente novamente.")
