import streamlit as st

def show_testimonials(db):
    st.title("Depoimentos")
    st.write("Partilhas deixadas por pessoas que passaram por este espaço.")
    try:
        rows=db.table("testimonials").select("display_name,rating,body,created_at,agent_id").eq("moderation_status","approved").order("created_at",desc=True).limit(100).execute().data
        agents=db.table("agents").select("id,name").execute().data
        names={a["id"]:a["name"] for a in agents}
    except Exception as exc:
        st.error(f"Não foi possível carregar os depoimentos: {exc}")
        return
    if not rows:
        st.info("Ainda não existem depoimentos publicados. As partilhas só aparecem depois de serem submetidas e aprovadas.")
        return
    for r in rows:
        with st.container(border=True):
            st.markdown(f"**{r.get('display_name') or 'Visitante'}** · {'★'*int(r['rating'])}")
            st.caption(f"Conversa com {names.get(r['agent_id'],'um consultor')} · {str(r['created_at'])[:10]}")
            st.write(r["body"])
            if r.get("agent_reply"):
                st.caption("Uma palavra de resposta")
                st.write(r["agent_reply"])
