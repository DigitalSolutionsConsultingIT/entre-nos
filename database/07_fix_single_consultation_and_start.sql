-- Entre Nós: uma única consulta ativa por utilizador e recuperação idempotente.
-- Executar no Supabase SQL Editor depois das migrações anteriores.
begin;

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
  v_existing_agent uuid;
begin
  if v_user is null then raise exception 'É necessário iniciar sessão.'; end if;
  if p_duration_seconds < 60 or p_duration_seconds > 14400 then
    raise exception 'Duração inválida.';
  end if;

  -- Serializa os cliques repetidos do mesmo utilizador.
  perform pg_advisory_xact_lock(hashtext(v_user::text));

  -- Liberta sessões abandonadas há mais de cinco minutos.
  update public.consultations c
     set status = 'interrupted', ended_at = now()
    from public.agent_sessions s
   where s.consultation_id = c.id
     and s.user_id = v_user
     and s.status = 'in_consultation'
     and coalesce(s.heartbeat_at, s.updated_at, s.started_at) < now() - interval '5 minutes'
     and c.status = 'active';

  update public.agent_sessions
     set status = 'available', consultation_id = null, user_id = null,
         ended_at = now(), heartbeat_at = null, updated_at = now()
   where user_id = v_user
     and status = 'in_consultation'
     and coalesce(heartbeat_at, updated_at, started_at) < now() - interval '5 minutes';

  -- Se já existe uma conversa ativa, devolve-a apenas se for com o mesmo consultor.
  select id, agent_id into v_cid, v_existing_agent
    from public.consultations
   where user_id = v_user and status = 'active'
   order by started_at desc
   limit 1
   for update;
  if v_cid is not null then
    if v_existing_agent = p_agent_id then return v_cid; end if;
    raise exception 'Já existe uma conversa ativa. Termine-a antes de iniciar outra.';
  end if;

  perform 1 from public.agents where id = p_agent_id and is_active for update;
  if not found then raise exception 'Consultor indisponível.'; end if;
  if not public.agent_is_scheduled(p_agent_id, now()) then
    raise exception 'Este consultor está fora do horário de atendimento.';
  end if;

  update public.consultations c
     set status = 'interrupted', ended_at = now()
    from public.agent_sessions s
   where s.consultation_id = c.id
     and s.agent_id = p_agent_id
     and s.status = 'in_consultation'
     and coalesce(s.heartbeat_at, s.updated_at, s.started_at) < now() - interval '5 minutes'
     and c.status = 'active';

  update public.agent_sessions
     set status = 'available', consultation_id = null, user_id = null,
         ended_at = now(), heartbeat_at = null, updated_at = now()
   where agent_id = p_agent_id
     and status = 'in_consultation'
     and coalesce(heartbeat_at, updated_at, started_at) < now() - interval '5 minutes';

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

revoke all on function public.start_consultation(uuid,integer) from public, anon;
grant execute on function public.start_consultation(uuid,integer) to authenticated;

commit;
