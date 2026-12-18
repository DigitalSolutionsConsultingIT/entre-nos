import streamlit as st

def render_account(db, user):
    st.title("A minha conta")
    st.write(f"Email: {user.get('email','')}")
    try:
        profile = db.table("profiles").select("display_name,username,preferred_language,created_at").eq("id",user["id"]).maybe_single().execute().data
        if profile:
            st.write(f"Nome: {profile.get('display_name','')}")
            st.write(f"Utilizador: {profile.get('username') or '—'}")
        rows = db.table("consultations").select("id,status,started_at,ended_at,agent_id").eq("user_id",user["id"]).order("started_at",desc=True).limit(50).execute().data or []
        st.metric("Consultas registadas", len(rows))
        if rows:
            st.dataframe(rows, use_container_width=True, hide_index=True)
        else:
            st.info("Ainda não tens consultas no teu histórico.")
    except Exception as exc:
        st.error(f"Não foi possível carregar a tua área pessoal: {exc}")
