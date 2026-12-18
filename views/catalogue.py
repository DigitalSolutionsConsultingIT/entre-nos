import streamlit as st
from core.db import get_admin_client

def render_catalogue(db, authenticated=False):
    st.title("Os nossos consultores")
    st.write("Conhece diferentes histórias, sensibilidades e formas de olhar para a vida. Escolhe com quem gostarias de conversar.")
    try:
        # Public columns only. Private prompts are never selected for the public catalogue.
        agents = db.table("agents").select("id,slug,name,age,biography,specialties,image_path").eq("is_active",True).order("name").execute().data or []
    except Exception as exc:
        st.error(f"Não foi possível carregar o catálogo. Confirma a configuração do Supabase e as permissões de leitura. Detalhe técnico: {exc}")
        return
    if not agents:
        st.info("O catálogo está a ser preparado. Os perfis serão apresentados aqui.")
        return
    cols = st.columns(3)
    for i, agent in enumerate(agents):
        with cols[i % 3]:
            img = agent.get("image_path")
            if img:
                if img.startswith("http"):
                    st.image(img, use_container_width=True)
                else:
                    try: st.image(img, use_container_width=True)
                    except Exception: pass
            st.markdown(f"#### {agent['name']}")
            st.caption(" · ".join(agent.get("specialties") or []))
            st.write(agent.get("biography") or "")
            if authenticated:
                if st.button("Ver disponibilidade / iniciar", key=f"agent_{agent['id']}", use_container_width=True):
                    try:
                        result = db.rpc("start_consultation", {"p_agent_id":agent["id"],"p_duration_seconds":1200}).execute()
                        st.session_state["consultation_id"] = result.data
                        st.rerun()
                    except Exception as exc:
                        st.warning(f"Não foi possível iniciar esta consulta: {exc}")
            else:
                st.caption("Entra na tua conta para iniciar uma conversa.")
