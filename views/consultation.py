import json
import streamlit as st
from datetime import datetime, timezone
from core.db import get_user_db
from core.chat_engine import generate_reply
from core.ui import local_image


def _normalise(value):
    if isinstance(value, dict):
        value = value.get('id') or value.get('consultation_id')
    if isinstance(value, list):
        value = value[0] if value else None
    return str(value).strip() if value is not None else None


def _rpc_append(db, cid, sender, content, metadata=None):
    result = db.rpc('append_consultation_message', {
        'p_consultation_id': cid,
        'p_sender': sender,
        'p_content': content,
        'p_metadata': metadata or {},
    }).execute()
    if result.data is False:
        raise RuntimeError('O Supabase não confirmou a gravação da mensagem.')


def _load_messages(db, cid):
    return (db.table('messages')
            .select('id,sender,content,status,metadata,created_at')
            .eq('consultation_id', cid).eq('status', 'sent')
            .order('created_at').execute().data or [])


def _agent_config(db, cid):
    data = db.rpc('get_consultation_agent_config', {'p_consultation_id': cid}).execute().data
    if isinstance(data, list):
        data = data[0] if data else None
    if not isinstance(data, dict):
        raise RuntimeError('Não foi possível carregar o perfil privado da consultora.')
    if not (data.get('system_prompt') or '').strip():
        raise RuntimeError('O prompt privado desta consultora está vazio na tabela agents.')
    return data


def _generate_and_save(db, cid, agent, history, user_message=None, opening=False):
    answer, elapsed_ms = generate_reply(agent, history, user_message=user_message, opening=opening)
    if not answer or not answer.strip():
        raise RuntimeError('O modelo de IA devolveu uma resposta vazia.')
    _rpc_append(db, cid, 'agent', answer.strip(), {'generation_ms': elapsed_ms})


def _show_feedback(db, cid, agent_name):
    st.success(f'A conversa com {agent_name} foi concluída e ficou guardada.')
    st.subheader('Gostaria de deixar um depoimento?')
    with st.form(f'feedback_form_{cid}'):
        rating = st.select_slider('Classificação', options=[1, 2, 3, 4, 5], value=5)
        body = st.text_area('O seu comentário', max_chars=1200)
        display = st.text_input('Nome a apresentar', value=(st.session_state.get('user') or {}).get('display_name') or 'Visitante')
        c1, c2 = st.columns(2)
        publish = c1.form_submit_button('Publicar depoimento', type='primary', use_container_width=True)
        skip = c2.form_submit_button('Saltar', use_container_width=True)
    if publish:
        if len((body or '').strip()) < 5:
            st.warning('Escreva pelo menos cinco caracteres ou escolha Saltar.')
        else:
            try:
                db.rpc('publish_consultation_testimonial', {'p_consultation_id': cid, 'p_rating': int(rating), 'p_body': body.strip(), 'p_display_name': (display or 'Visitante').strip() or 'Visitante'}).execute()
                st.session_state.pop('feedback_consultation_id', None)
                st.rerun()
            except Exception as exc:
                st.error(f'Não foi possível publicar o depoimento: {exc}')
    if skip:
        try:
            db.rpc('skip_consultation_testimonial', {'p_consultation_id': cid}).execute()
            st.session_state.pop('feedback_consultation_id', None)
            st.rerun()
        except Exception as exc:
            st.error(f'Não foi possível guardar a opção: {exc}')


def show_consultation(page_map):
    st.title('A minha conversa')
    user = st.session_state.get('user') or {}
    db = get_user_db()

    feedback_cid = st.session_state.get('feedback_consultation_id')
    if feedback_cid:
        try:
            row = (db.table('consultations').select('agent_id,agents(name)').eq('id', feedback_cid).eq('user_id', user.get('id')).single().execute().data or {})
            name = (row.get('agents') or {}).get('name', 'a consultora')
        except Exception:
            name = 'a consultora'
        _show_feedback(db, feedback_cid, name)
        return

    if not user.get('id'):
        st.info('Entre na sua conta para iniciar uma conversa.')
        return

    cid = _normalise(st.session_state.get('consultation_id'))
    if not cid:
        st.info('Escolha uma consultora para começar.')
        if st.button('Ver consultoras', type='primary'):
            st.switch_page(page_map['Os nossos consultores'])
        return

    try:
        consultation = (db.table('consultations').select('id,user_id,agent_id,status,started_at,planned_duration_seconds,transcript_text')
                        .eq('id', cid).eq('user_id', user['id']).maybe_single().execute().data)
        if not consultation or consultation.get('status') != 'active':
            st.session_state.consultation_id = None
            st.info('Esta conversa já terminou. Pode consultar o histórico na sua conta.')
            return
        agent = _agent_config(db, cid)
    except Exception as exc:
        st.error(f'Não foi possível preparar a conversa: {type(exc).__name__}: {exc}')
        return

    col1, col2 = st.columns([1, 3], vertical_alignment='center')
    with col1:
        photo = local_image(agent.get('image_path'))
        if photo:
            st.image(photo, use_container_width=True)
    with col2:
        st.subheader(agent.get('name', 'A sua consultora'))
        st.caption('Conversa privada · pode escrever com tranquilidade.')

    messages = _load_messages(db, cid)
    # O primeiro passo é recolher o contexto de forma simples e iniciar a IA imediatamente.
    has_context = any((m.get('metadata') or {}).get('kind') == 'initial_context' for m in messages)
    if not has_context:
        st.markdown('### Antes de começarmos')
        st.caption('Estes dados ajudam a consultora a adaptar a conversa. A data de nascimento é opcional.')
        with st.form(f'initial_context_{cid}'):
            full_name = st.text_input('Nome completo')
            dob = st.date_input('Data de nascimento (opcional)', value=None, format='DD/MM/YYYY')
            topic = st.text_area('Sobre o que gostaria de conversar?', placeholder='Conte brevemente o que a trouxe aqui…')
            begin = st.form_submit_button('Começar conversa', type='primary', use_container_width=True)
        if begin:
            if not full_name.strip() or not topic.strip():
                st.warning('Indique o seu nome e o assunto que gostaria de abordar.')
                return
            context = f'DADOS INICIAIS PARTILHADOS PELA PESSOA\nNome completo: {full_name.strip()}\nData de nascimento: {dob.strftime("%d/%m/%Y") if dob else "Não indicada"}\nAssunto: {topic.strip()}'
            try:
                _rpc_append(db, cid, 'user', context, {'kind': 'initial_context'})
                messages = _load_messages(db, cid)
                with st.spinner(f'{agent.get("name", "A consultora")} está a preparar a primeira mensagem…'):
                    _generate_and_save(db, cid, agent, messages, opening=True)
                st.rerun()
            except Exception as exc:
                st.error(f'Não foi possível iniciar a conversa: {type(exc).__name__}: {exc}')
        return

    # Se a sessão tiver contexto mas ainda não tiver resposta inicial, cria-a agora.
    visible_agent = [m for m in messages if m.get('sender') == 'agent']
    if not visible_agent:
        try:
            with st.spinner(f'{agent.get("name", "A consultora")} está a preparar a primeira mensagem…'):
                _generate_and_save(db, cid, agent, messages, opening=True)
            st.rerun()
        except Exception as exc:
            st.error(f'A primeira resposta falhou: {type(exc).__name__}: {exc}')
            if st.button('Tentar novamente', key=f'retry_open_{cid}'):
                st.rerun()
            return

    started = consultation.get('started_at')
    if started:
        try:
            dt = datetime.fromisoformat(str(started).replace('Z', '+00:00'))
            elapsed = max(0, int((datetime.now(timezone.utc) - dt).total_seconds()))
            st.metric('Tempo de conversa', f'{elapsed // 60:02d}:{elapsed % 60:02d}')
        except Exception:
            pass

    st.markdown('### Conversa')
    for msg in messages:
        meta = msg.get('metadata') or {}
        if meta.get('kind') == 'initial_context':
            continue
        role = 'assistant' if msg.get('sender') == 'agent' else 'user'
        with st.chat_message(role, avatar='🌿' if role == 'assistant' else '🙂'):
            st.write(msg.get('content') or '')

    with st.form(f'new_chat_form_{cid}', clear_on_submit=True):
        user_text = st.text_area('A sua mensagem', height=100, max_chars=4000, placeholder='Escreva aqui a sua mensagem…')
        send = st.form_submit_button('Enviar mensagem', type='primary', use_container_width=True)
    if send:
        if not (user_text or '').strip():
            st.warning('Escreva uma mensagem antes de enviar.')
        else:
            try:
                _rpc_append(db, cid, 'user', user_text.strip())
                history = _load_messages(db, cid)
                with st.spinner(f'{agent.get("name", "A consultora")} está a responder…'):
                    _generate_and_save(db, cid, agent, history)
                st.rerun()
            except Exception as exc:
                st.error(f'Não foi possível concluir a resposta: {type(exc).__name__}: {exc}')
                st.caption('A mensagem enviada pode já estar guardada. Recarregue a página antes de a reenviar para evitar duplicados.')

    st.divider()
    if st.button('Terminar conversa', type='primary', use_container_width=True):
        try:
            db.rpc('close_consultation', {'p_consultation_id': cid}).execute()
            st.session_state.consultation_id = None
            st.session_state.feedback_consultation_id = cid
            st.rerun()
        except Exception as exc:
            st.error(f'Não foi possível terminar a conversa: {type(exc).__name__}: {exc}')
