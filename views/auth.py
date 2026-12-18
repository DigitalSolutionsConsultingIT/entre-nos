import streamlit as st

def render_auth(db):
    st.markdown("### A tua área")
    login_tab, signup_tab = st.tabs(["Entrar", "Criar conta"])
    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Palavra-passe", type="password")
            submitted = st.form_submit_button("Entrar", use_container_width=True)
        if submitted:
            try:
                result = db.auth.sign_in_with_password({"email": email.strip(), "password": password})
                st.session_state["user"] = {"id": result.user.id, "email": result.user.email}
                st.success("Sessão iniciada.")
                st.rerun()
            except Exception:
                st.error("Não foi possível iniciar sessão. Confirma o email e a palavra-passe.")
    with signup_tab:
        with st.form("signup_form"):
            name = st.text_input("Nome")
            username = st.text_input("Nome de utilizador")
            email = st.text_input("Email", key="signup_email")
            password = st.text_input("Palavra-passe", type="password", key="signup_password")
            submitted = st.form_submit_button("Criar conta", use_container_width=True)
        if submitted:
            if not all([name.strip(), username.strip(), email.strip(), password]):
                st.warning("Preenche todos os campos.")
            elif len(password) < 8:
                st.warning("A palavra-passe deve ter pelo menos 8 caracteres.")
            else:
                try:
                    result = db.auth.sign_up({"email":email.strip(),"password":password,
                        "options":{"data":{"display_name":name.strip(),"username":username.strip()}}})
                    if result.session:
                        st.session_state["user"]={"id":result.user.id,"email":result.user.email}
                        st.success("Conta criada.")
                        st.rerun()
                    else:
                        st.success("Registo criado. Verifica o teu email para confirmar a conta.")
                except Exception:
                    st.error("Não foi possível criar a conta. Verifica se o email já está registado.")
