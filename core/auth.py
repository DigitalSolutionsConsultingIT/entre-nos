import streamlit as st
from core.db import get_user_db, get_admin_db


def _save_session(result):
    if not getattr(result, "user", None) or not getattr(result, "session", None):
        raise RuntimeError("O Supabase criou o utilizador, mas não devolveu uma sessão de acesso.")
    st.session_state.user = {"id": result.user.id, "email": result.user.email}
    st.session_state.access_token = result.session.access_token
    st.session_state.refresh_token = result.session.refresh_token


def _friendly_auth_error(exc, operation="registo"):
    """Mensagem útil sem expor chaves, tokens ou detalhes internos ao visitante."""
    raw = str(exc or "")
    msg = raw.lower()
    print(f"Entre Nós: {operation} falhou ({type(exc).__name__}): {raw}")
    if any(x in msg for x in ("already registered", "already exists", "already been registered", "user already registered")):
        return "Já existe uma conta com este email. Entre com a palavra-passe que já utiliza."
    if any(x in msg for x in ("supabase_secret_key", "supabase_service_role_key", "falta configurar")):
        return ("O registo sem email de confirmação ainda não está configurado no servidor. "
                "Em Streamlit → Manage app → Settings → Secrets, configure SUPABASE_SECRET_KEY "
                "com a chave privada do Supabase (ou SUPABASE_SERVICE_ROLE_KEY com a service_role antiga).")
    if any(x in msg for x in ("invalid api key", "invalid jwt", "signature verification failed", "unauthorized", "forbidden")):
        return ("A chave privada do Supabase configurada nos Secrets não foi aceite. "
                "Confirme SUPABASE_SECRET_KEY ou SUPABASE_SERVICE_ROLE_KEY. Não coloque essa chave no GitHub.")
    if "password" in msg and any(x in msg for x in ("weak", "short", "at least", "length")):
        return "A palavra-passe não cumpre os requisitos do Supabase. Escolha outra com pelo menos 10 caracteres."
    if "email" in msg and any(x in msg for x in ("invalid", "valid")):
        return "O endereço de email não parece válido. Confirme-o e tente novamente."
    if "rate limit" in msg or "too many requests" in msg:
        return "Foram feitas demasiadas tentativas seguidas. Aguarde um pouco e tente novamente."
    return (f"Não foi possível concluir o {operation}. Verifique os Secrets do Supabase e tente novamente. "
            f"Detalhe técnico registado nos logs: {type(exc).__name__}.")


def register(email: str, password: str, display_name: str):
    email = (email or "").strip().lower()
    display_name = (display_name or "").strip()
    if not email or not display_name or not password:
        st.warning("Preencha o nome, o email e a palavra-passe.")
        return False
    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
        st.warning("Introduza um endereço de email válido.")
        return False
    if len(password) < 10:
        st.warning("A palavra-passe deve ter pelo menos 10 caracteres.")
        return False

    try:
        # Criação administrativa com email confirmado desde o início.
        # Não dispara email de confirmação; a palavra-passe continua no Supabase Auth.
        get_admin_db().auth.admin.create_user({
            "email": email,
            "password": password,
            "email_confirm": True,
            "user_metadata": {"display_name": display_name},
        })
        result = get_user_db().auth.sign_in_with_password({"email": email, "password": password})
        _save_session(result)
        st.success("Conta criada. Já pode começar a utilizar o Entre Nós.")
        return True
    except Exception as exc:
        st.error(_friendly_auth_error(exc, "registo"))
        return False


def login(email: str, password: str):
    email = (email or "").strip().lower()
    if not email or not password:
        st.warning("Introduza o email e a palavra-passe.")
        return False
    if "@" not in email:
        st.warning("Entre com o endereço de email utilizado no registo.")
        return False
    try:
        result = get_user_db().auth.sign_in_with_password({"email": email, "password": password})
        _save_session(result)
        return True
    except Exception as exc:
        msg = str(exc).lower()
        print(f"Entre Nós: login falhou ({type(exc).__name__}): {exc}")
        if "email not confirmed" in msg or "not confirmed" in msg:
            st.error("Esta conta antiga ainda não está confirmada. Confirme-a uma única vez em Supabase → Authentication → Users.")
        elif "invalid login credentials" in msg or "invalid credentials" in msg:
            st.error("Email ou palavra-passe incorretos. Se ainda não tem conta, escolha «Criar conta».")
        else:
            st.error(f"Não foi possível entrar. Verifique a ligação ao Supabase. Detalhe registado: {type(exc).__name__}.")
        return False


def logout():
    try:
        get_user_db().auth.sign_out()
    except Exception:
        pass
    for key in ("user", "access_token", "refresh_token", "consultation_id", "user_db", "admin_db"):
        st.session_state.pop(key, None)
