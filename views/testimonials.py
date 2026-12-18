import streamlit as st
from datetime import datetime


def _date_label(value):
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).astimezone().strftime("%d/%m/%Y")
    except Exception:
        return str(value or "")[:10]


def show_testimonials(db):
    st.title("Depoimentos")
    st.write("Partilhas de quem encontrou aqui um momento de escuta e reflexão.")
    try:
        rows = db.table("testimonials").select(
            "display_name,rating,body,created_at,agent_id,agent_reply"
        ).order("created_at", desc=True).limit(100).execute().data or []
        agents = db.table("agents").select("id,name").eq("is_active", True).execute().data or []
        names = {a["id"]: a["name"] for a in agents}
    except Exception as exc:
        print(f"Entre Nós: erro nos depoimentos: {type(exc).__name__}: {exc}")
        st.error("Não foi possível carregar os depoimentos neste momento.")
        return
    if not rows:
        st.info("Ainda não existem depoimentos partilhados.")
        return
    for row in rows:
        with st.container(border=True):
            rating = max(1, min(5, int(row.get("rating") or 5)))
            st.markdown(f"**{row.get('display_name') or 'Visitante'}**　{'★' * rating}{'☆' * (5-rating)}")
            st.caption(f"{names.get(row.get('agent_id'), 'Entre Nós')} · {_date_label(row.get('created_at'))}")
            st.write(row.get("body") or "")
            if row.get("agent_reply"):
                st.markdown("*Uma palavra de resposta*")
                st.write(row["agent_reply"])
