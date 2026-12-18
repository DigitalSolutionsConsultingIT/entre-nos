import streamlit as st
from core.ui import local_image


def show_profile(db, page_map):
    agent_id = st.session_state.get("profile_agent_id")
    if not agent_id:
        st.info("Escolha um consultor no catálogo.")
        if st.button("Ver consultores"):
            st.switch_page(page_map["Os nossos consultores"])
        return
    try:
        agent = db.table("agents").select("id,slug,name,age,biography,specialties,image_path,is_active").eq("id", agent_id).eq("is_active", True).single().execute().data
        rows = db.table("testimonials").select("display_name,rating,body,created_at,agent_reply").eq("agent_id", agent_id).eq("moderation_status", "approved").order("created_at", desc=True).limit(50).execute().data or []
        status_rows = db.table("agent_public_status").select("status").eq("agent_id", agent_id).limit(1).execute().data or []
        status = status_rows[0]["status"] if status_rows else "Estado por confirmar"
    except Exception:
        st.error("Não foi possível carregar este perfil neste momento.")
        return
    if not agent:
        st.warning("Este perfil já não está disponível.")
        return
    if st.button("← Voltar aos consultores"):
        st.switch_page(page_map["Os nossos consultores"])
    left, right = st.columns([1, 1.6], gap="large")
    with left:
        image = local_image(agent.get("image_path"))
        if image:
            st.image(image, use_container_width=True)
    with right:
        st.title(agent["name"])
        st.caption(("🟢 " if status == "Disponível" else "🟡 " if status == "Em consulta" else "⚪ ") + status)
        if agent.get("specialties"):
            st.caption(" · ".join(agent["specialties"]))
        st.write(agent.get("biography") or "")
        if st.session_state.get("user"):
            if status == "Disponível":
                if st.button("Iniciar conversa", type="primary", use_container_width=True, key=f"profile_start_{agent_id}"):
                    try:
                        result = db.rpc("start_consultation", {"p_agent_id": agent_id, "p_duration_seconds": 1200}).execute()
                        cid = result.data
                        if isinstance(cid, dict):
                            cid = cid.get("id") or cid.get("consultation_id") or cid.get("start_consultation")
                        if isinstance(cid, (list, tuple)):
                            cid = cid[0] if cid else None
                        if not cid:
                            raise RuntimeError("A base de dados não devolveu o ID da consulta.")
                        st.session_state.consultation_id = str(cid)
                        st.session_state.selected_agent_id = agent_id
                        st.switch_page(page_map["A minha consulta"])
                    except Exception as exc:
                        st.error(f"Não foi possível iniciar a conversa. {str(exc)[:240]}")
            else:
                st.button("Indisponível neste momento", disabled=True, use_container_width=True)
        else:
            st.info("Entre na sua conta para iniciar uma conversa.")
            if st.button("Entrar / Criar conta", type="primary"):
                st.switch_page(page_map["Entrar / Criar conta"])
    st.divider()
    st.subheader(f"Depoimentos sobre {agent['name']}")
    if not rows:
        st.caption("Ainda não existem depoimentos publicados para este perfil.")
    for row in rows:
        with st.container(border=True):
            rating = max(1, min(5, int(row.get("rating") or 5)))
            st.markdown(f"**{row.get('display_name') or 'Visitante'}**　{'★' * rating}{'☆' * (5-rating)}")
            st.caption(str(row.get("created_at") or "")[:10])
            st.write(row.get("body") or "")
            if row.get("agent_reply"):
                st.caption("Resposta")
                st.write(row["agent_reply"])
