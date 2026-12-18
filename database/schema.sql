-- ENTRE NÓS | Supabase schema
-- Execute once in Supabase SQL Editor using a project with pgcrypto available.
create extension if not exists pgcrypto;
create extension if not exists pg_cron;

-- Profiles: authentication remains in Supabase Auth; never store passwords here.
create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text not null,
  username text unique,
  preferred_language text not null default 'pt-PT',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.agents (
  id uuid primary key default gen_random_uuid(),
  slug text not null unique,
  name text not null,
  age integer,
  biography text not null default '',
  specialties text[] not null default '{}',
  image_path text,
  system_prompt text not null,
  consultation_methodology text not null default '',
  opening_message text not null default '',
  information_to_collect jsonb not null default '[]'::jsonb,
  sensitivity_rules text not null default '',
  interpretation_style text not null default '',
  closing_methodology text not null default '',
  language_code text not null default 'pt-PT',
  min_response_chars integer not null default 80 check (min_response_chars between 1 and 4000),
  max_response_chars integer not null default 450 check (max_response_chars between 20 and 8000),
  initial_message_delay_seconds integer not null default 3 check (initial_message_delay_seconds between 0 and 30),
  min_response_delay_seconds integer not null default 50 check (min_response_delay_seconds between 1 and 600),
  max_response_delay_seconds integer not null default 150 check (max_response_delay_seconds between 1 and 900),
  temperature numeric(3,2) not null default 0.75 check (temperature between 0 and 2),
  max_history_messages integer not null default 24 check (max_history_messages between 2 and 200),
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint response_delay_order check (max_response_delay_seconds >= min_response_delay_seconds),
  constraint response_length_order check (max_response_chars >= min_response_chars)
);

create table if not exists public.agent_schedules (
  id uuid primary key default gen_random_uuid(),
  agent_id uuid not null references public.agents(id) on delete cascade,
  weekday smallint not null check (weekday between 0 and 6), -- 0 Sunday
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
  on public.agent_sessions(agent_id) where status = 'in_consultation';

create table if not exists public.messages (
  id bigint generated always as identity primary key,
  consultation_id uuid not null references public.consultations(id) on delete cascade,
  sender text not null check (sender in ('user','agent','system')),
  content text not null,
  status text not null default 'sent' check (status in ('pending','sent','failed')),
  scheduled_for timestamptz,
  sent_at timestamptz,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index if not exists messages_consultation_created_idx
  on public.messages(consultation_id, created_at);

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

-- Updated-at helper
create or replace function public.set_updated_at()
returns trigger language plpgsql as $$
begin new.updated_at = now(); return new; end;
$$;

drop trigger if exists profiles_updated_at on public.profiles;
create trigger profiles_updated_at before update on public.profiles
for each row execute function public.set_updated_at();
drop trigger if exists agents_updated_at on public.agents;
create trigger agents_updated_at before update on public.agents
for each row execute function public.set_updated_at();

-- Create profile automatically after Supabase Auth signup.
create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into public.profiles(id, display_name, username)
  values (
    new.id,
    coalesce(new.raw_user_meta_data->>'display_name', split_part(new.email,'@',1)),
    nullif(new.raw_user_meta_data->>'username','')
  )
  on conflict (id) do nothing;
  return new;
end;
$$;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users
for each row execute procedure public.handle_new_user();

-- Atomically reserve a consultant. A row lock prevents two users reserving the same agent.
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
  v_consultation uuid;
begin
  if v_user is null then raise exception 'Authentication required'; end if;
  if p_duration_seconds < 60 or p_duration_seconds > 14400 then
    raise exception 'Invalid consultation duration';
  end if;

  perform 1 from public.agents where id = p_agent_id and is_active = true for update;
  if not found then raise exception 'Consultant unavailable'; end if;

  if exists (
    select 1 from public.agent_sessions
    where agent_id = p_agent_id and status = 'in_consultation'
  ) then raise exception 'Consultant already in consultation'; end if;

  if exists (
    select 1 from public.consultations
    where user_id = v_user and status = 'active'
  ) then raise exception 'You already have an active consultation'; end if;

  insert into public.consultations(user_id, agent_id, planned_duration_seconds)
  values(v_user, p_agent_id, p_duration_seconds)
  returning id into v_consultation;

  insert into public.agent_sessions(agent_id, consultation_id, user_id, status, heartbeat_at, started_at)
  values(p_agent_id, v_consultation, v_user, 'in_consultation', now(), now())
  on conflict (agent_id) where status = 'in_consultation'
  do nothing;

  if not found then
    update public.consultations set status = 'interrupted', ended_at = now()
    where id = v_consultation;
    raise exception 'Consultant already in consultation';
  end if;

  return v_consultation;
end;
$$;

create or replace function public.heartbeat_consultation(p_consultation_id uuid)
returns void language plpgsql security definer set search_path = public as $$
begin
  update public.consultations
  set last_activity_at = now()
  where id = p_consultation_id and user_id = auth.uid() and status = 'active';
  update public.agent_sessions
  set heartbeat_at = now(), updated_at = now()
  where consultation_id = p_consultation_id and user_id = auth.uid()
    and status = 'in_consultation';
end;
$$;

-- Timer reaching zero does NOT close the consultation. Client closes it explicitly.
create or replace function public.close_consultation(p_consultation_id uuid)
returns void language plpgsql security definer set search_path = public as $$
declare v_agent uuid;
begin
  update public.consultations
  set status = 'completed', ended_at = now(), last_activity_at = now()
  where id = p_consultation_id and user_id = auth.uid() and status = 'active'
  returning agent_id into v_agent;

  if v_agent is null then raise exception 'Consultation not found or already closed'; end if;

  update public.agent_sessions
  set status = 'available', consultation_id = null, user_id = null,
      ended_at = now(), heartbeat_at = null, updated_at = now()
  where consultation_id = p_consultation_id;
end;
$$;

-- Admin-only cleanup function; invoke from a trusted scheduled backend, never expose service key.
create or replace function public.release_stale_sessions(p_stale_minutes integer default 5)
returns integer language plpgsql security definer set search_path = public as $$
declare v_count integer;
begin
  update public.consultations c
  set status = 'interrupted', ended_at = now()
  from public.agent_sessions s
  where s.consultation_id = c.id
    and s.status = 'in_consultation'
    and s.heartbeat_at < now() - make_interval(mins => p_stale_minutes)
    and c.status = 'active';

  get diagnostics v_count = row_count;

  update public.agent_sessions
  set status = 'available', consultation_id = null, user_id = null,
      ended_at = now(), heartbeat_at = null, updated_at = now()
  where status = 'in_consultation'
    and heartbeat_at < now() - make_interval(mins => p_stale_minutes);

  return v_count;
end;
$$;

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

create policy "profiles_select_own" on public.profiles for select using (id = auth.uid());
create policy "profiles_update_own" on public.profiles for update using (id = auth.uid()) with check (id = auth.uid());

create policy "agents_public_active" on public.agents for select using (is_active = true);
-- NOTE: agents.system_prompt is sensitive. For production, expose public agent fields via a view
-- and deny direct client access to the agents table. The Python server should use a backend role
-- or a separate public view. This starter uses anon/authenticated read only for active rows;
-- do not grant the service-role key to the browser or client.
revoke all on public.agents from anon, authenticated;
grant select (id, slug, name, age, biography, specialties, image_path, language_code, is_active)
on public.agents to anon, authenticated;

create policy "schedules_public_read" on public.agent_schedules for select using (true);
create policy "exceptions_public_read" on public.agent_exceptions for select using (true);

create policy "consultations_select_own" on public.consultations for select using (user_id = auth.uid());
create policy "consultations_insert_own" on public.consultations for insert with check (user_id = auth.uid());
-- Session occupancy is not directly exposed to users in this starter.
-- Add a narrowly scoped public availability view/RPC before displaying live statuses.

create policy "messages_select_own_consultation" on public.messages for select
using (exists (select 1 from public.consultations c where c.id = consultation_id and c.user_id = auth.uid()));
create policy "messages_insert_user_own" on public.messages for insert
with check (sender = 'user' and exists (
  select 1 from public.consultations c where c.id = consultation_id and c.user_id = auth.uid() and c.status = 'active'
));

create policy "interactions_select_own" on public.agent_interactions for select
using (exists (select 1 from public.consultations c where c.id = consultation_id and c.user_id = auth.uid()));
create policy "summaries_select_own" on public.consultation_summaries for select
using (exists (select 1 from public.consultations c where c.id = consultation_id and c.user_id = auth.uid()));

create policy "testimonials_public_approved" on public.testimonials for select using (moderation_status = 'approved');
create policy "testimonials_insert_own_completed" on public.testimonials for insert
with check (user_id = auth.uid() and exists (
  select 1 from public.consultations c where c.id = consultation_id
  and c.user_id = auth.uid() and c.status = 'completed'
));

-- Do not grant anon/authenticated direct access to private prompts, summaries, or admin settings.
revoke all on public.agent_interactions from anon, authenticated;
revoke all on public.consultation_summaries from anon, authenticated;
revoke all on public.platform_settings from anon, authenticated;

-- Consultant records and private prompts will be inserted separately using a private setup process.

-- IMPORTANT: `agents.system_prompt` and other private configuration columns are
-- deliberately not granted to anon/authenticated. The Streamlit server reads them
-- with SUPABASE_SERVICE_ROLE_KEY. Keep that key exclusively in Streamlit Secrets.
-- Never place it in frontend/browser code, GitHub, or user-visible output.
