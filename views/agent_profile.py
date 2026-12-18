import streamlit as st
from core.ui import local_image


def _go_to_chat(db, agent, page_map):
    user = st.session_state.get("user") or {}
    active = (db.table("consultations").select("id,agent_id")
              .eq("user_id", user["id"]).eq("status", "active")
              .order("started_at", desc=True).limit(1).execute().data or [])
    if active:
        st.session_state.consultation_id = str(active[0]["id"])
        st.session_state.selected_agent_id = active[0]["agent_id"]
        if active[0]["agent_id"] != agent["id"]:
            st.warning("Já tem uma conversa ativa com outro consultor. Vamos abri-la primeiro.")
    else:
        result = db.rpc("start_consultation", {
            "p_agent_id": agent["id"], "p_duration_seconds": 1200,
        }).execute()
        cid = result.data
        if isinstance(cid, dict):
            cid = cid.get("id") or cid.get("start_consultation") or cid.get("consultation_id")
        if isinstance(cid, (list, tuple)):
            cid = cid[0] if cid else None
        if not cid:
            raise RuntimeError("O Supabase não devolveu o identificador da consulta.")
        st.session_state.consultation_id = str(cid)
        st.session_state.selected_agent_id = agent["id"]
    st.switch_page(page_map["A minha consulta"])


def show_agent_profile(db, page_map, logged_in):
    agent_id = st.session_state.get("selected_agent_id")
    if not agent_id:
        st.info("Escolha primeiro um consultor no catálogo.")
        if st.button("Voltar aos consultores"):
            st.switch_page(page_map["Os nossos consultores"])
        return
    try:
        agent = (db.table("agents").select(
            "id,slug,name,age,biography,specialties,image_path,is_active"
        ).eq("id", agent_id).eq("is_active", True).single().execute().data)
    except Exception:
        st.error("Não foi possível abrir este perfil. Volte ao catálogo e tente novamente.")
        return
    if st.button("← Voltar aos consultores"):
        st.switch_page(page_map["Os nossos consultores"])
    left, right = st.columns([1, 1.65], gap="large")
    with left:
        image_path = local_image(agent.get("image_path"))
        if image_path:
            st.image(image_path, use_container_width=True)
    with right:
        st.title(agent["name"])
        try:
            status_rows = db.table("agent_public_status").select("status").eq("agent_id", agent["id"]).limit(1).execute().data or []
            status = status_rows[0]["status"] if status_rows else "Estado por confirmar"
        except Exception:
            status = "Estado por confirmar"
        st.caption(("🟢 " if status == "Disponível" else "🟡 " if status == "Em consulta" else "⚪ ") + status)
        if agent.get("specialties"):
            st.caption(" · ".join(agent["specialties"]))
        st.write(agent.get("biography") or "")
        if logged_in and status == "Disponível":
            if st.button("Iniciar conversa", type="primary", use_container_width=True):
                try:
                    _go_to_chat(db, agent, page_map)
                except Exception as exc:
                    print(f"Entre Nós: erro ao iniciar chat: {type(exc).__name__}: {exc}")
                    st.error("Não foi possível abrir a conversa. A sua conta e os registos existentes foram preservados.")
        elif not logged_in:
            st.info("Entre na sua conta para iniciar uma conversa.")
        else:
            st.button("Indisponível neste momento", disabled=True, use_container_width=True)
    st.divider()
    st.subheader(f"Depoimentos sobre {agent['name']}")
    try:
        reviews = (db.table("testimonials").select("display_name,rating,body,created_at")
                   .eq("agent_id", agent["id"]).eq("moderation_status", "approved")
                   .order("created_at", desc=True).limit(50).execute().data or [])
    except Exception:
        reviews = []
        st.caption("Os depoimentos não estão disponíveis neste momento.")
    if not reviews:
        st.info("Ainda não existem depoimentos publicados para este consultor.")
    for review in reviews:
        with st.container(border=True):
            rating = max(1, min(5, int(review.get("rating") or 5)))
            st.markdown(f"**{review.get('display_name') or 'Visitante'}**　{'★' * rating}{'☆' * (5-rating)}")
            st.caption(str(review.get("created_at") or "")[:10])
            st.write(review.get("body") or "")
