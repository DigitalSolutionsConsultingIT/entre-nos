-- ENTRE NÓS | Chat sem chave privada no Streamlit + consultas sempre novas
-- Executar uma vez no SQL Editor do Supabase, depois das migrações anteriores.
-- Não apaga consultas nem mensagens: as consultas anteriores ficam no histórico.
begin;

-- Cada clique inicia uma NOVA consulta. Uma consulta ativa anterior do mesmo
-- utilizador é encerrada como interrupted, mantendo todas as mensagens.
create or replace function public.start_consultation(
  p_agent_id uuid,
  p_duration_seconds integer default 1200
)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
  v_user uuid := auth.uid();
  v_cid uuid;
begin
  if v_user is null then raise exception 'É necessário iniciar sessão.'; end if;
  if p_duration_seconds < 60 or p_duration_seconds > 14400 then
    raise exception 'Duração inválida.';
  end if;
  perform pg_advisory_xact_lock(hashtext(v_user::text));

  -- Fecha a consulta anterior do próprio utilizador, se existir.
  update public.consultations
     set status = 'interrupted', ended_at = now(), last_activity_at = now()
   where user_id = v_user and status = 'active';

  update public.agent_sessions
     set status = 'available', consultation_id = null, user_id = null,
         ended_at = now(), heartbeat_at = null, updated_at = now()
   where user_id = v_user and status = 'in_consultation';

  -- Liberta sessões abandonadas do consultor pretendido.
  update public.consultations c
     set status = 'interrupted', ended_at = now(), last_activity_at = now()
    from public.agent_sessions s
   where s.consultation_id = c.id and s.agent_id = p_agent_id
     and s.status = 'in_consultation'
     and coalesce(s.heartbeat_at, s.updated_at, s.started_at) < now() - interval '5 minutes'
     and c.status = 'active';
  update public.agent_sessions
     set status = 'available', consultation_id = null, user_id = null,
         ended_at = now(), heartbeat_at = null, updated_at = now()
   where agent_id = p_agent_id and status = 'in_consultation'
     and coalesce(heartbeat_at, updated_at, started_at) < now() - interval '5 minutes';

  perform 1 from public.agents where id = p_agent_id and is_active for update;
  if not found then raise exception 'Consultor indisponível.'; end if;
  if not public.agent_is_scheduled(p_agent_id, now()) then
    raise exception 'Este consultor está fora do horário de atendimento.';
  end if;
  if exists (select 1 from public.agent_sessions
              where agent_id = p_agent_id and status = 'in_consultation') then
    raise exception 'Este consultor já está em consulta.';
  end if;

  insert into public.consultations(user_id, agent_id, planned_duration_seconds)
  values (v_user, p_agent_id, p_duration_seconds)
  returning id into v_cid;

  insert into public.agent_sessions(agent_id, consultation_id, user_id, status, heartbeat_at, started_at)
  values (p_agent_id, v_cid, v_user, 'in_consultation', now(), now());

  insert into public.messages(consultation_id, sender, content, status, scheduled_for, metadata)
  select v_cid, 'agent', '', 'pending',
         now() + make_interval(secs => a.initial_message_delay_seconds),
         jsonb_build_object('kind', 'opening', 'delay_seconds', a.initial_message_delay_seconds)
    from public.agents a where a.id = p_agent_id;
  return v_cid;
end;
$$;

-- Devolve a configuração privada apenas ao dono de uma consulta ativa.
-- Assim, o chat não precisa de uma chave service-role/secret no Streamlit.
create or replace function public.get_consultation_agent_config(p_consultation_id uuid)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare v_config jsonb;
begin
  if auth.uid() is null then raise exception 'É necessário iniciar sessão.'; end if;
  select jsonb_build_object(
    'id', a.id, 'slug', a.slug, 'name', a.name, 'age', a.age,
    'biography', a.biography, 'specialties', a.specialties, 'image_path', a.image_path,
    'system_prompt', a.system_prompt,
    'consultation_methodology', a.consultation_methodology,
    'opening_message', a.opening_message,
    'information_to_collect', a.information_to_collect,
    'sensitivity_rules', a.sensitivity_rules,
    'interpretation_style', a.interpretation_style,
    'closing_methodology', a.closing_methodology,
    'language_code', a.language_code,
    'min_response_chars', a.min_response_chars,
    'max_response_chars', a.max_response_chars,
    'initial_message_delay_seconds', a.initial_message_delay_seconds,
    'min_response_delay_seconds', a.min_response_delay_seconds,
    'max_response_delay_seconds', a.max_response_delay_seconds,
    'temperature', a.temperature,
    'max_history_messages', a.max_history_messages
  ) into v_config
  from public.consultations c join public.agents a on a.id = c.agent_id
  where c.id = p_consultation_id and c.user_id = auth.uid() and c.status = 'active';
  if v_config is null then raise exception 'Consulta ativa não encontrada para esta conta.'; end if;
  return v_config;
end;
$$;

-- Reivindica uma resposta vencida. Só o dono da consulta pode fazê-lo.
create or replace function public.claim_due_agent_message(p_message_id bigint)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare v_message jsonb;
begin
  if auth.uid() is null then raise exception 'É necessário iniciar sessão.'; end if;
  update public.messages m
     set status = 'processing'
   where m.id = p_message_id and m.sender = 'agent' and m.status = 'pending'
     and (m.scheduled_for is null or m.scheduled_for <= now())
     and exists (select 1 from public.consultations c
                  where c.id = m.consultation_id and c.user_id = auth.uid() and c.status = 'active')
  returning to_jsonb(m) into v_message;
  return v_message;
end;
$$;

create or replace function public.complete_agent_message(
  p_message_id bigint, p_content text, p_generation_ms integer default 0
)
returns boolean
language plpgsql
security definer
set search_path = public
as $$
declare v_updated integer;
begin
  if auth.uid() is null then raise exception 'É necessário iniciar sessão.'; end if;
  if char_length(coalesce(p_content,'')) < 1 or char_length(p_content) > 4000 then
    raise exception 'Resposta inválida.';
  end if;
  update public.messages m
     set content = p_content, status = 'sent', sent_at = now(),
         metadata = coalesce(m.metadata,'{}'::jsonb) || jsonb_build_object('generation_ms', greatest(0,coalesce(p_generation_ms,0)))
   where m.id = p_message_id and m.sender = 'agent' and m.status = 'processing'
     and exists (select 1 from public.consultations c
                  where c.id = m.consultation_id and c.user_id = auth.uid() and c.status = 'active');
  get diagnostics v_updated = row_count;
  return v_updated = 1;
end;
$$;

create or replace function public.fail_agent_message(p_message_id bigint)
returns boolean
language plpgsql
security definer
set search_path = public
as $$
declare v_updated integer;
begin
  if auth.uid() is null then raise exception 'É necessário iniciar sessão.'; end if;
  update public.messages m
     set status = 'failed', content = 'Peço desculpa, tive uma dificuldade a preparar a resposta. Pode tentar enviar novamente?'
   where m.id = p_message_id and m.sender = 'agent' and m.status = 'processing'
     and exists (select 1 from public.consultations c
                  where c.id = m.consultation_id and c.user_id = auth.uid() and c.status = 'active');
  get diagnostics v_updated = row_count;
  return v_updated = 1;
end;
$$;

revoke all on function public.start_consultation(uuid,integer) from public, anon;
revoke all on function public.get_consultation_agent_config(uuid) from public, anon;
revoke all on function public.claim_due_agent_message(bigint) from public, anon;
revoke all on function public.complete_agent_message(bigint,text,integer) from public, anon;
revoke all on function public.fail_agent_message(bigint) from public, anon;
grant execute on function public.start_consultation(uuid,integer) to authenticated;
grant execute on function public.get_consultation_agent_config(uuid) to authenticated;
grant execute on function public.claim_due_agent_message(bigint) to authenticated;
grant execute on function public.complete_agent_message(bigint,text,integer) to authenticated;
grant execute on function public.fail_agent_message(bigint) to authenticated;

commit;
