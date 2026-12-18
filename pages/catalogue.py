import streamlit as st
def show_catalogue(db, public=False):
    st.subheader("Os nossos consultores")
    try:
        agents=db.table("agents").select("id,slug,name,age,biography,specialties,image_path").eq("is_active",True).order("name").execute().data
    except Exception as exc:
        st.error(f"Erro ao carregar consultores: {exc}")
        return
    if not agents:
        st.info("Ainda não existem consultores publicados. Execute o schema.sql no Supabase.")
        return
    cols=st.columns(3)
    for i,a in enumerate(agents):
        with cols[i%3]:
            path=a.get("image_path")
            if path:
                try: st.image(path, use_container_width=True)
                except Exception: pass
            st.markdown(f"**{a['name']}**")
            st.caption(", ".join(a.get("specialties") or []))
            st.write(a.get("biography",""))
            if not public and st.button("Iniciar consulta",key=f"start_{a['id']}",use_container_width=True):
                try:
                    res=db.rpc("start_consultation",{"p_agent_id":a["id"],"p_duration_seconds":1200}).execute()
                    st.session_state.consultation_id=res.data
                    st.rerun()
                except Exception as exc: st.warning(f"Não foi possível iniciar: {exc}")
