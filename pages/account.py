import streamlit as st
def show_account(db):
    user=st.session_state.user
    st.subheader("A minha conta")
    st.write(f"Email: {user.get('email')}")
    try:
        rows=db.table("consultations").select("id,status,started_at,ended_at,agent_id").eq("user_id",user["id"]).order("started_at",desc=True).limit(30).execute().data
        st.metric("Consultas registadas",len(rows))
        st.dataframe(rows,use_container_width=True)
    except Exception as exc: st.error(f"Não foi possível carregar o histórico: {exc}")
