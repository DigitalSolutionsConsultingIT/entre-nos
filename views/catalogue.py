import streamlit as st
from core.ui import local_image


def _get_statuses(db):
    try:
        rows = db.table("agent_public_status").select("agent_id,status").execute().data or []
        return {r["agent_id"]: r["status"] for r in rows}
    except Exception:
        return {}


def show_catalogue(db, logged_in, page_map=None, compact=False, limit=None):
    if not compact:
        st.title("Os nossos consultores")
        st.write("Cada pessoa tem o seu jeito de conversar. Conheça as histórias, os temas e as diferentes formas de olhar para a vida.")
    try:
        agents = db.table("agents").select(
            "id,slug,name,age,biography,specialties,image_path,is_active"
        ).eq("is_active", True).order("name").execute().data or []
    except Exception:
        st.error("Não foi possível carregar os consultores. Confirme se o catálogo foi preparado no Supabase.")
        return
    if not agents:
        st.info("O catálogo está a ser preparado. Volte dentro de instantes.")
        return
    statuses = _get_statuses(db)
    if limit:
        agents = agents[:limit]
    cols = st.columns(3)
    for i, agent in enumerate(agents):
        with cols[i % 3]:
            with st.container(border=True):
                img = local_image(agent.get("image_path"))
                if img:
                    st.image(img, use_container_width=True)
                st.markdown(f"### {agent['name']}")
                status = statuses.get(agent["id"], "Estado por confirmar")
                icon = {"Disponível": "🟢", "Em consulta": "🟡", "Indisponível": "⚪"}.get(status, "⚪")
                st.caption(f"{icon} {status}")
                specialties = agent.get("specialties") or []
                if specialties:
                    st.caption(" · ".join(specialties))
                if agent.get("biography"):
                    st.write(agent["biography"])
                if logged_in:
                    if status == "Disponível":
                        if st.button("Iniciar conversa", key=f"start_{agent['id']}", use_container_width=True, type="primary"):
                            try:
                                result = db.rpc("start_consultation", {
                                    "p_agent_id": agent["id"],
                                    "p_duration_seconds": 1200,
                                }).execute()
                                consultation_id = result.data
                                if isinstance(consultation_id, dict):
                                    consultation_id = consultation_id.get("id") or consultation_id.get("start_consultation") or consultation_id.get("consultation_id")
                                if isinstance(consultation_id, (list, tuple)):
                                    consultation_id = consultation_id[0] if consultation_id else None
                                if not consultation_id:
                                    raise RuntimeError("A base de dados não devolveu o identificador da conversa.")
                                st.session_state.consultation_id = str(consultation_id)
                                st.session_state.selected_agent_id = agent["id"]
                                if page_map and "A minha consulta" in page_map:
                                    st.switch_page(page_map["A minha consulta"])
                                else:
                                    st.success("Conversa iniciada. Abra a área A minha consulta.")
                            except Exception:
                                st.warning("Não foi possível iniciar agora. O horário pode ter terminado ou a pessoa pode já estar noutra conversa.")
                    elif status == "Em consulta":
                        st.button("Em conversa neste momento", key=f"busy_{agent['id']}", disabled=True, use_container_width=True)
                    else:
                        st.button("Indisponível neste momento", key=f"off_{agent['id']}", disabled=True, use_container_width=True)
                elif not compact:
                    st.caption("Entre na sua conta para iniciar uma conversa.")
    if not logged_in and not compact:
        st.info("Para iniciar uma conversa, entre na sua conta ou crie uma conta gratuita.")
        if page_map and "Entrar / Criar conta" in page_map:
            if st.button("Entrar / Criar conta", type="primary"):
                st.switch_page(page_map["Entrar / Criar conta"])
