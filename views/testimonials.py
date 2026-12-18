import streamlit as st


def show_testimonials(db):
    st.title("Depoimentos")
    st.write("Palavras partilhadas por quem encontrou aqui um momento de escuta e reflexão.")
    try:
        rows = db.table("testimonials").select(
            "display_name,rating,body,created_at,agent_id,agent_reply"
        ).eq("moderation_status", "approved").order("created_at", desc=True).limit(100).execute().data or []
        agents = db.table("agents").select("id,name").eq("is_active", True).execute().data or []
        names = {a["id"]: a["name"] for a in agents}
    except Exception:
        st.error("Não foi possível carregar os depoimentos. Confirme a estrutura da tabela no Supabase e execute a migração de correção incluída no projeto.")
        return
    if not rows:
        st.info("Ainda não existem depoimentos publicados. As partilhas submetidas ficam pendentes até serem revistas.")
        return
    for idx, row in enumerate(rows):
        with st.container(border=True):
            rating = max(1, min(5, int(row.get("rating") or 5)))
            st.markdown(f"**{row.get('display_name') or 'Visitante'}**　{'★' * rating}{'☆' * (5-rating)}")
            agent_name = names.get(row.get("agent_id"), "Entre Nós")
            date_text = str(row.get("created_at") or "")[:10]
            st.caption(f"Partilha · {agent_name} · {date_text}")
            st.write(row.get("body") or "")
            if row.get("agent_id"):
                if st.button(f"Ver perfil de {agent_name}", key=f"testimonial_profile_{idx}_{row['agent_id']}"):
                    st.session_state.profile_agent_id = row["agent_id"]
                    st.switch_page(st.session_state.page_map["Perfil do consultor"])
            if row.get("agent_reply"):
                st.markdown("*Uma palavra de resposta*")
                st.write(row["agent_reply"])
