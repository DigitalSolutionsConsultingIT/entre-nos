-- ENTRE NÓS | ESQUEMA SUPABASE FINAL
-- Executar uma vez no SQL Editor do projeto Supabase.
-- As chaves nunca são colocadas neste ficheiro.
create extension if not exists pgcrypto;

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text not null,
  username text unique,
  email text,
  preferred_language text not null default 'pt-PT',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create unique index if not exists profiles_email_lower_uidx on public.profiles(lower(email)) where email is not null;

create table if not exists public.agents (
  id uuid primary key default gen_random_uuid(),
  slug text not null unique,
  name text not null,
  age integer,
  biography text not null default '',
  specialties text[] not null default '{}',
  image_path text,
  system_prompt text not null default '',
  consultation_methodology text not null default '',
  opening_message text not null default '',
  information_to_collect jsonb not null default '[]'::jsonb,
  sensitivity_rules text not null default '',
  interpretation_style text not null default '',
  closing_methodology text not null default '',
  language_code text not null default 'pt-PT',
  min_response_chars integer not null default 80 check (min_response_chars between 1 and 4000),
  max_response_chars integer not null default 450 check (max_response_chars between 80 and 1200),
  initial_message_delay_seconds integer not null default 3 check (initial_message_delay_seconds between 0 and 30),
  min_response_delay_seconds integer not null default 50 check (min_response_delay_seconds between 1 and 600),
  max_response_delay_seconds integer not null default 150 check (max_response_delay_seconds between 1 and 900),
  temperature numeric(3,2) not null default 0.75 check (temperature between 0 and 2),
  max_history_messages integer not null default 30 check (max_history_messages between 2 and 200),
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint response_delay_order check (max_response_delay_seconds >= min_response_delay_seconds),
  constraint response_length_order check (max_response_chars >= min_response_chars)
);

create table if not exists public.agent_schedules (
  id uuid primary key default gen_random_uuid(),
  agent_id uuid not null references public.agents(id) on delete cascade,
  weekday smallint not null check (weekday between 0 and 6), -- 0 domingo
  start_time time not null,
  end_time time not null,
  timezone text not null default 'Europe/Lisbon',
  enabled boolean not null default true,
  created_at timestamptz not null default now(),
  unique(agent_id, weekday, start_time, end_time)
);

create table if not exists public.agent_exceptions (
  id uuid primary key default gen_random_uuid(),
  agent_id uuid not null references public.agents(id) on delete cascade,
  exception_date date not null,
  is_available boolean not null default false,
  start_time time,
  end_time time,
  note text,
  created_at timestamptz not null default now(),
  unique(agent_id, exception_date)
);

create table if not exists public.consultations (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete restrict,
  agent_id uuid not null references public.agents(id) on delete restrict,
  status text not null default 'active' check (status in ('active','completed','interrupted','expired')),
  started_at timestamptz not null default now(),
  ended_at timestamptz,
  planned_duration_seconds integer not null default 1200 check (planned_duration_seconds between 60 and 14400),
  timer_expired_at timestamptz,
  topic text,
  context_summary text,
  user_display_name text,
  last_activity_at timestamptz not null default now(),
  created_at timestamptz not null default now()
);

create table if not exists public.agent_sessions (
  id uuid primary key default gen_random_uuid(),
  agent_id uuid not null references public.agents(id) on delete cascade,
  consultation_id uuid unique references public.consultations(id) on delete set null,
  user_id uuid references public.profiles(id) on delete set null,
  status text not null default 'available' check (status in ('available','in_consultation','unavailable')),
  heartbeat_at timestamptz,
  started_at timestamptz,
  ended_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create unique index if not exists one_active_session_per_agent
  on public.agent_sessions(agent_id) where status='in_consultation';

create table if not exists public.messages (
  id bigint generated always as identity primary key,
  consultation_id uuid not null references public.consultations(id) on delete cascade,
  sender text not null check (sender in ('user','agent','system')),
  content text not null default '',
  status text not null default 'sent' check (status in ('pending','processing','sent','failed')),
  scheduled_for timestamptz,
  sent_at timestamptz,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index if not exists messages_consultation_created_idx
  on public.messages(consultation_id, created_at);
create unique index if not exists one_pending_agent_message_per_consultation
  on public.messages(consultation_id) where sender='agent' and status in ('pending','processing');

create table if not exists public.agent_interactions (
  id uuid primary key default gen_random_uuid(),
  consultation_id uuid not null references public.consultations(id) on delete cascade,
  user_message_id bigint references public.messages(id) on delete set null,
  agent_message_id bigint references public.messages(id) on delete set null,
  delay_seconds integer,
  generation_ms integer,
  outcome text not null default 'completed',
  created_at timestamptz not null default now()
);

create table if not exists public.consultation_summaries (
  consultation_id uuid primary key references public.consultations(id) on delete cascade,
  summary text not null default '',
  known_details jsonb not null default '{}'::jsonb,
  current_stage text not null default 'welcome',
  emotional_context text,
  updated_at timestamptz not null default now()
);

create table if not exists public.testimonials (
  id uuid primary key default gen_random_uuid(),
  consultation_id uuid not null unique references public.consultations(id) on delete cascade,
  user_id uuid not null references public.profiles(id) on delete cascade,
  agent_id uuid not null references public.agents(id) on delete cascade,
  display_name text not null default 'Visitante',
  rating smallint not null check (rating between 1 and 5),
  body text not null check (char_length(body) between 5 and 1200),
  moderation_status text not null default 'pending' check (moderation_status in ('pending','approved','rejected')),
  agent_reply text,
  created_at timestamptz not null default now()
);

create table if not exists public.platform_settings (
  key text primary key,
  value jsonb not null,
  updated_at timestamptz not null default now()
);

create table if not exists public.admin_users (
  user_id uuid primary key references auth.users(id) on delete cascade,
  created_at timestamptz not null default now()
);

create or replace function public.set_updated_at()
returns trigger language plpgsql as $$
begin new.updated_at=now(); return new; end;
$$;

drop trigger if exists profiles_updated_at on public.profiles;
create trigger profiles_updated_at before update on public.profiles
for each row execute function public.set_updated_at();

create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path=public as $$
begin
  insert into public.profiles(id,display_name,username,email)
  values(new.id,coalesce(nullif(new.raw_user_meta_data->>'display_name',''),split_part(new.email,'@',1)),
         nullif(new.raw_user_meta_data->>'username',''),new.email)
  on conflict(id) do update set email=excluded.email;
  return new;
end;
$$;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users
for each row execute function public.handle_new_user();

-- Disponibilidade: exceções de data prevalecem sobre horários semanais.
create or replace function public.agent_is_scheduled(p_agent uuid, p_at timestamptz default now())
returns boolean language plpgsql stable security definer set search_path=public as $$
declare
  v_tz text := 'Europe/Lisbon';
  v_local timestamp;
  v_weekday integer;
  v_clock time;
  v_exception public.agent_exceptions%rowtype;
begin
  select coalesce((select timezone from public.agent_schedules where agent_id=p_agent limit 1),'Europe/Lisbon') into v_tz;
  v_local := p_at at time zone v_tz;
  v_weekday := extract(dow from v_local)::integer;
  v_clock := v_local::time;
  select * into v_exception from public.agent_exceptions where agent_id=p_agent and exception_date=v_local::date;
  if found then
    if not v_exception.is_available then return false; end if;
    if v_exception.start_time is null or v_exception.end_time is null then return true; end if;
    if v_exception.start_time <= v_exception.end_time then
      return v_clock >= v_exception.start_time and v_clock < v_exception.end_time;
    end if;
    return v_clock >= v_exception.start_time or v_clock < v_exception.end_time;
  end if;
  return exists(
    select 1 from public.agent_schedules s
    where s.agent_id=p_agent and s.weekday=v_weekday and s.enabled
      and (
        (s.weekday=v_weekday and s.start_time <= s.end_time and v_clock >= s.start_time and v_clock < s.end_time)
        or (s.weekday=v_weekday and s.start_time > s.end_time and v_clock >= s.start_time)
        or (s.weekday=(v_weekday+6)%7 and s.start_time > s.end_time and v_clock < s.end_time)
      )
  );
end;
$$;

create or replace function public.start_consultation(p_agent_id uuid, p_duration_seconds integer default 1200)
returns uuid language plpgsql security definer set search_path=public as $$
declare v_user uuid := auth.uid(); v_cid uuid;
begin
  if v_user is null then raise exception 'É necessário iniciar sessão.'; end if;
  if p_duration_seconds < 60 or p_duration_seconds > 14400 then raise exception 'Duração inválida.'; end if;

  perform 1 from public.agents where id=p_agent_id and is_active for update;
  if not found then raise exception 'Consultor indisponível.'; end if;
  if not public.agent_is_scheduled(p_agent_id,now()) then raise exception 'Este consultor está fora do horário de atendimento.'; end if;
  update public.consultations c set status='interrupted',ended_at=now()
    from public.agent_sessions s
    where s.consultation_id=c.id and s.agent_id=p_agent_id and s.status='in_consultation'
      and coalesce(s.heartbeat_at, s.updated_at, s.started_at) < now() - interval '5 minutes' and c.status='active';
  update public.agent_sessions set status='available',consultation_id=null,user_id=null,ended_at=now(),heartbeat_at=null,updated_at=now()
    where agent_id=p_agent_id and status='in_consultation' and coalesce(heartbeat_at, updated_at, started_at) < now() - interval '5 minutes';
  if exists(select 1 from public.agent_sessions where agent_id=p_agent_id and status='in_consultation') then
    raise exception 'Este consultor já está em consulta.';
  end if;
  if exists(select 1 from public.consultations where user_id=v_user and status='active') then
    raise exception 'Já tem uma consulta ativa.';
  end if;

  insert into public.consultations(user_id,agent_id,planned_duration_seconds)
  values(v_user,p_agent_id,p_duration_seconds) returning id into v_cid;

  insert into public.agent_sessions(agent_id,consultation_id,user_id,status,heartbeat_at,started_at)
  values(p_agent_id,v_cid,v_user,'in_consultation',now(),now());

  insert into public.messages(consultation_id,sender,content,status,scheduled_for,metadata)
  select v_cid,'agent','', 'pending',
         now() + make_interval(secs => a.initial_message_delay_seconds),
         jsonb_build_object('kind','opening','delay_seconds',a.initial_message_delay_seconds)
  from public.agents a where a.id=p_agent_id;

  return v_cid;
end;
$$;

create or replace function public.heartbeat_consultation(p_consultation_id uuid)
returns void language plpgsql security definer set search_path=public as $$
begin
  update public.consultations set last_activity_at=now()
  where id=p_consultation_id and user_id=auth.uid() and status='active';
  update public.agent_sessions set heartbeat_at=now(),updated_at=now()
  where consultation_id=p_consultation_id and user_id=auth.uid() and status='in_consultation';
end;
$$;

create or replace function public.close_consultation(p_consultation_id uuid)
returns void language plpgsql security definer set search_path=public as $$
declare v_agent uuid;
begin
  update public.consultations set status='completed',ended_at=now(),last_activity_at=now()
  where id=p_consultation_id and user_id=auth.uid() and status='active'
  returning agent_id into v_agent;
  if v_agent is null then raise exception 'Consulta não encontrada ou já terminada.'; end if;
  update public.agent_sessions set status='available',consultation_id=null,user_id=null,
    ended_at=now(),heartbeat_at=null,updated_at=now()
  where consultation_id=p_consultation_id;
end;
$$;

create or replace function public.enqueue_user_message(p_consultation_id uuid,p_content text,p_delay_seconds integer)
returns bigint language plpgsql security definer set search_path=public as $$
declare v_message bigint;
begin
  if auth.uid() is null then raise exception 'É necessário iniciar sessão.'; end if;
  if char_length(trim(p_content)) < 1 or char_length(p_content)>4000 then raise exception 'Mensagem inválida.'; end if;
  if p_delay_seconds < 5 or p_delay_seconds > 30 then raise exception 'Intervalo inválido.'; end if;
  perform 1 from public.consultations where id=p_consultation_id and user_id=auth.uid() and status='active' for update;
  if not found then raise exception 'Consulta não ativa.'; end if;
  if exists(select 1 from public.messages where consultation_id=p_consultation_id and sender='agent' and status in ('pending','processing')) then
    raise exception 'A resposta anterior ainda está a ser preparada.';
  end if;
  insert into public.messages(consultation_id,sender,content,status,sent_at)
  values(p_consultation_id,'user',trim(p_content),'sent',now()) returning id into v_message;
  insert into public.messages(consultation_id,sender,content,status,scheduled_for,metadata)
  values(p_consultation_id,'agent','', 'pending',
    now()+make_interval(secs=>p_delay_seconds),jsonb_build_object('kind','reply','delay_seconds',p_delay_seconds));
  update public.consultations set last_activity_at=now() where id=p_consultation_id;
  update public.agent_sessions set heartbeat_at=now(),updated_at=now() where consultation_id=p_consultation_id;
  return v_message;
end;
$$;

create or replace function public.release_stale_sessions(p_stale_minutes integer default 5)
returns integer language plpgsql security definer set search_path=public as $$
declare v_count integer;
begin
  update public.consultations c set status='interrupted',ended_at=now()
  from public.agent_sessions s
  where s.consultation_id=c.id and s.status='in_consultation'
    and s.heartbeat_at < now()-make_interval(mins=>p_stale_minutes) and c.status='active';
  get diagnostics v_count=row_count;
  update public.agent_sessions set status='available',consultation_id=null,user_id=null,
    ended_at=now(),heartbeat_at=null,updated_at=now()
  where status='in_consultation' and heartbeat_at < now()-make_interval(mins=>p_stale_minutes);
  return v_count;
end;
$$;

-- Public availability view: no user message or private prompt is exposed.
create or replace view public.agent_public_status as
select a.id as agent_id,
       case when exists(select 1 from public.agent_sessions s where s.agent_id=a.id and s.status='in_consultation'
              and coalesce(s.heartbeat_at,s.updated_at,s.started_at) > now() - interval '5 minutes')
            then 'Em consulta'
            when not public.agent_is_scheduled(a.id,now()) then 'Indisponível'
            else 'Disponível' end as status
from public.agents a where a.is_active=true;

-- RLS
alter table public.profiles enable row level security;
alter table public.agents enable row level security;
alter table public.agent_schedules enable row level security;
alter table public.agent_exceptions enable row level security;
alter table public.consultations enable row level security;
alter table public.agent_sessions enable row level security;
alter table public.messages enable row level security;
alter table public.agent_interactions enable row level security;
alter table public.consultation_summaries enable row level security;
alter table public.testimonials enable row level security;
alter table public.platform_settings enable row level security;
alter table public.admin_users enable row level security;

drop policy if exists profiles_select_own on public.profiles;
create policy profiles_select_own on public.profiles for select using(id=auth.uid());
drop policy if exists profiles_update_own on public.profiles;
create policy profiles_update_own on public.profiles for update using(id=auth.uid()) with check(id=auth.uid());

drop policy if exists agents_public_active on public.agents;
create policy agents_public_active on public.agents for select using(is_active=true);
revoke all on public.agents from anon,authenticated;
grant select(id,slug,name,age,biography,specialties,image_path,language_code,is_active)
on public.agents to anon,authenticated;

drop policy if exists schedules_public_read on public.agent_schedules;
create policy schedules_public_read on public.agent_schedules for select using(true);
drop policy if exists exceptions_public_read on public.agent_exceptions;
create policy exceptions_public_read on public.agent_exceptions for select using(true);

drop policy if exists consultations_select_own on public.consultations;
create policy consultations_select_own on public.consultations for select using(user_id=auth.uid());
drop policy if exists messages_select_own_consultation on public.messages;
create policy messages_select_own_consultation on public.messages for select
using(exists(select 1 from public.consultations c where c.id=consultation_id and c.user_id=auth.uid()));
drop policy if exists testimonials_public_approved on public.testimonials;
create policy testimonials_public_approved on public.testimonials for select using(moderation_status='approved');
drop policy if exists testimonials_insert_own_completed on public.testimonials;
create policy testimonials_insert_own_completed on public.testimonials for insert with check(
  user_id=auth.uid() and exists(select 1 from public.consultations c where c.id=consultation_id
  and c.user_id=auth.uid() and c.status='completed' and c.agent_id=testimonials.agent_id));

-- Do not grant direct access to private prompts, sessions, interactions, summaries or settings.
revoke all on public.agent_sessions from anon,authenticated;
revoke all on public.agent_interactions from anon,authenticated;
revoke all on public.consultation_summaries from anon,authenticated;
revoke all on public.platform_settings from anon,authenticated;
revoke all on public.admin_users from anon,authenticated;
revoke all on public.messages from anon,authenticated;
grant select on public.messages to authenticated;
revoke all on public.testimonials from anon, authenticated;
grant select(display_name,rating,body,created_at,agent_id,agent_reply,moderation_status)
  on public.testimonials to anon, authenticated;
grant insert(consultation_id,user_id,agent_id,display_name,rating,body)
  on public.testimonials to authenticated;
revoke all on public.agent_schedules, public.agent_exceptions from anon, authenticated;
grant select on public.agent_public_status to anon,authenticated;
grant select on public.consultations to authenticated;
grant select,update on public.profiles to authenticated;

revoke all on function public.start_consultation(uuid,integer) from public,anon;
revoke all on function public.heartbeat_consultation(uuid) from public,anon;
revoke all on function public.close_consultation(uuid) from public,anon;
revoke all on function public.enqueue_user_message(uuid,text,integer) from public,anon;
revoke all on function public.release_stale_sessions(integer) from public,anon,authenticated;
grant execute on function public.start_consultation(uuid,integer) to authenticated;
grant execute on function public.heartbeat_consultation(uuid) to authenticated;
grant execute on function public.close_consultation(uuid) to authenticated;
grant execute on function public.enqueue_user_message(uuid,text,integer) to authenticated;
grant execute on function public.release_stale_sessions(integer) to service_role;

-- Trigger: public catalogue images resolve to local GitHub repository paths.
