import streamlit as st
from core.ui import local_image
from core.db import get_admin_db

def _status_map():
    try:
        rows=get_admin_db().table("agent_public_status").select("agent_id,status").execute().data
        return {r["agent_id"]:r["status"] for r in rows}
    except Exception:
        return {}

def show_catalogue(db, logged_in, compact=False):
    if not compact:
        st.title("Os nossos consultores")
        st.write("Conheça as diferentes personalidades, histórias e formas de reflexão.")
    try:
        agents=db.table("agents").select("id,slug,name,age,biography,specialties,image_path,is_active").eq("is_active",True).order("name").execute().data
    except Exception as exc:
        st.error(f"Não foi possível carregar os consultores: {exc}")
        return
    statuses=_status_map()
    if not agents:
        st.info("O catálogo ainda não foi carregado. Execute os ficheiros SQL pela ordem indicada no guia.")
        return
    cols=st.columns(3)
    for i,a in enumerate(agents):
        with cols[i%3]:
            img=local_image(a.get("image_path"))
            if img: st.image(img,use_container_width=True)
            st.markdown(f"### {a['name']}")
            status=statuses.get(a["id"],"Indisponível")
            color={"Disponível":"🟢","Em consulta":"🟡","Indisponível":"⚪"}.get(status,"⚪")
            st.caption(f"{color} {status}")
            st.caption(" · ".join(a.get("specialties") or []))
            bio=(a.get("biography","") or "").replace("Personagem virtual fictícia, ","").replace("Personagem virtual fictícia ","")
            st.write(bio)
            if logged_in:
                if status=="Disponível":
                    if st.button("Iniciar consulta",key=f"start_{a['id']}",use_container_width=True):
                        try:
                            result=db.rpc("start_consultation",{"p_agent_id":a["id"],"p_duration_seconds":1200}).execute()
                            st.session_state.consultation_id=result.data
                            st.session_state.selected_agent_id=a["id"]
                            st.session_state.page="Consulta"
                            st.rerun()
                        except Exception as exc:
                            st.warning(str(exc))
                else:
                    st.button("Indisponível neste momento",key=f"disabled_{a['id']}",disabled=True,use_container_width=True)
            elif not compact:
                st.caption("Entre na sua conta para iniciar uma consulta.")
