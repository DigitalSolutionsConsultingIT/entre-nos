import streamlit as st
from datetime import datetime

def show_account(db):
    user=st.session_state.user
    st.title("A minha conta")
    profile=None
    try:
        profile=db.table("profiles").select("display_name,username,preferred_language,created_at").eq("id",user["id"]).single().execute().data
    except Exception:
        pass
    st.write(f"**Nome:** {(profile or {}).get('display_name','')}")
    st.write(f"**Email:** {user.get('email','')}")
    try:
        rows=db.table("consultations").select("id,status,started_at,ended_at,agent_id").eq("user_id",user["id"]).order("started_at",desc=True).limit(50).execute().data
        agents=db.table("agents").select("id,name").execute().data
        names={a["id"]:a["name"] for a in agents}
        st.metric("Consultas registadas",len(rows))
        if rows:
            for c in rows:
                with st.container(border=True):
                    st.write(f"**{names.get(c['agent_id'],'Consultor')}** · {c['status']}")
                    st.caption(f"Início: {c['started_at']}")
                    if c["status"]=="completed":
                        with st.expander("Deixar depoimento"):
                            rating=st.select_slider("Avaliação",options=[1,2,3,4,5],value=5,key=f"rating_{c['id']}")
                            body=st.text_area("A sua partilha",max_chars=1200,key=f"body_{c['id']}")
                            display=st.text_input("Nome a apresentar",value=profile.get("display_name","Visitante") if profile else "Visitante",key=f"display_{c['id']}")
                            if st.button("Enviar para aprovação",key=f"send_{c['id']}"):
                                try:
                                    db.table("testimonials").insert({"consultation_id":c["id"],"user_id":user["id"],"agent_id":c["agent_id"],"display_name":display or "Visitante","rating":rating,"body":body}).execute()
                                    st.success("Obrigado. O depoimento ficará visível depois de ser aprovado.")
                                except Exception as exc:
                                    st.warning(f"Não foi possível enviar: {exc}")
        else:
            st.info("Ainda não existem consultas no seu histórico.")
    except Exception as exc:
        st.error(f"Não foi possível carregar a conta: {exc}")
