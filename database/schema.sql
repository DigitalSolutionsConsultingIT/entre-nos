-- ENTRE NÓS | Supabase schema v2
create extension if not exists pgcrypto;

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
  opening_message text not null default '',
  min_response_chars integer not null default 60,
  max_response_chars integer not null default 450,
  initial_message_delay_seconds integer not null default 3,
  min_response_delay_seconds integer not null default 50,
  max_response_delay_seconds integer not null default 150,
  temperature numeric(3,2) not null default 0.7,
  max_history_messages integer not null default 24,
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (max_response_chars >= min_response_chars),
  check (max_response_delay_seconds >= min_response_delay_seconds)
);

create table if not exists public.agent_schedules (
  id uuid primary key default gen_random_uuid(),
  agent_id uuid not null references public.agents(id) on delete cascade,
  weekday smallint not null check (weekday between 0 and 6),
  start_time time not null,
  end_time time not null,
  timezone text not null default 'Europe/Lisbon',
  enabled boolean not null default true
);

create table if not exists public.agent_exceptions (
  id uuid primary key default gen_random_uuid(),
  agent_id uuid not null references public.agents(id) on delete cascade,
  exception_date date not null,
  is_available boolean not null default false,
  start_time time,
  end_time time,
  note text,
  unique(agent_id,exception_date)
);

create table if not exists public.consultations (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete restrict,
  agent_id uuid not null references public.agents(id) on delete restrict,
  status text not null default 'active' check (status in ('active','completed','interrupted','expired')),
  started_at timestamptz not null default now(),
  ended_at timestamptz,
  planned_duration_seconds integer not null default 1200,
  last_activity_at timestamptz not null default now()
);

create table if not exists public.agent_sessions (
  id uuid primary key default gen_random_uuid(),
  agent_id uuid not null references public.agents(id) on delete cascade,
  consultation_id uuid unique references public.consultations(id) on delete set null,
  user_id uuid references public.profiles(id) on delete set null,
  status text not null default 'available' check (status in ('available','in_consultation','unavailable')),
  heartbeat_at timestamptz,
  started_at timestamptz,
  ended_at timestamptz
);
create unique index if not exists one_live_session_per_agent on public.agent_sessions(agent_id) where status='in_consultation';

create table if not exists public.messages (
  id bigint generated always as identity primary key,
  consultation_id uuid not null references public.consultations(id) on delete cascade,
  sender text not null check (sender in ('user','agent','system')),
  content text not null default '',
  status text not null default 'sent' check (status in ('pending','sent','failed')),
  scheduled_for timestamptz,
  sent_at timestamptz,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index if not exists messages_consultation_created_idx on public.messages(consultation_id,created_at);

create table if not exists public.testimonials (
  id uuid primary key default gen_random_uuid(),
  consultation_id uuid not null unique references public.consultations(id) on delete cascade,
  user_id uuid not null references public.profiles(id) on delete cascade,
  agent_id uuid not null references public.agents(id) on delete cascade,
  rating smallint not null check (rating between 1 and 5),
  body text not null check (char_length(body) between 5 and 1200),
  moderation_status text not null default 'pending' check (moderation_status in ('pending','approved','rejected')),
  created_at timestamptz not null default now()
);

create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path=public as $$
begin
  insert into public.profiles(id,display_name,username)
  values(new.id,coalesce(new.raw_user_meta_data->>'display_name',split_part(new.email,'@',1)),nullif(new.raw_user_meta_data->>'username',''))
  on conflict(id) do nothing;
  return new;
end; $$;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users for each row execute procedure public.handle_new_user();

create or replace function public.start_consultation(p_agent_id uuid,p_duration_seconds integer default 1200)
returns uuid language plpgsql security definer set search_path=public as $$
declare v_user uuid:=auth.uid(); v_cid uuid;
begin
  if v_user is null then raise exception 'Authentication required'; end if;
  if not exists(select 1 from public.agents where id=p_agent_id and is_active) then raise exception 'Consultant unavailable'; end if;
  perform pg_advisory_xact_lock(hashtext(p_agent_id::text));
  if exists(select 1 from public.agent_sessions where agent_id=p_agent_id and status='in_consultation') then raise exception 'Consultant already in consultation'; end if;
  if exists(select 1 from public.consultations where user_id=v_user and status='active') then raise exception 'You already have an active consultation'; end if;
  insert into public.consultations(user_id,agent_id,planned_duration_seconds) values(v_user,p_agent_id,p_duration_seconds) returning id into v_cid;
  insert into public.agent_sessions(agent_id,consultation_id,user_id,status,heartbeat_at,started_at)
  values(p_agent_id,v_cid,v_user,'in_consultation',now(),now());
  return v_cid;
end; $$;

create or replace function public.heartbeat_consultation(p_consultation_id uuid)
returns void language plpgsql security definer set search_path=public as $$
begin
 update public.consultations set last_activity_at=now() where id=p_consultation_id and user_id=auth.uid() and status='active';
 update public.agent_sessions set heartbeat_at=now() where consultation_id=p_consultation_id and user_id=auth.uid() and status='in_consultation';
end; $$;

create or replace function public.close_consultation(p_consultation_id uuid)
returns void language plpgsql security definer set search_path=public as $$
declare v_agent uuid;
begin
 update public.consultations set status='completed',ended_at=now() where id=p_consultation_id and user_id=auth.uid() and status='active' returning agent_id into v_agent;
 if v_agent is null then raise exception 'Consultation not found'; end if;
 update public.agent_sessions set status='available',consultation_id=null,user_id=null,heartbeat_at=null,ended_at=now() where consultation_id=p_consultation_id;
end; $$;

alter table public.profiles enable row level security;
alter table public.agents enable row level security;
alter table public.agent_schedules enable row level security;
alter table public.agent_exceptions enable row level security;
alter table public.consultations enable row level security;
alter table public.agent_sessions enable row level security;
alter table public.messages enable row level security;
alter table public.testimonials enable row level security;

create policy "profile own read" on public.profiles for select using(id=auth.uid());
create policy "profile own update" on public.profiles for update using(id=auth.uid()) with check(id=auth.uid());
create policy "active agent public read" on public.agents for select using(is_active=true);
revoke all on public.agents from anon,authenticated;
grant select(id,slug,name,age,biography,specialties,image_path,is_active) on public.agents to anon,authenticated;
create policy "schedule public read" on public.agent_schedules for select using(true);
create policy "exceptions public read" on public.agent_exceptions for select using(true);
create policy "consultation own read" on public.consultations for select using(user_id=auth.uid());
create policy "sessions own read" on public.agent_sessions for select to authenticated using(user_id=auth.uid());
create policy "messages own read" on public.messages for select using(exists(select 1 from public.consultations c where c.id=consultation_id and c.user_id=auth.uid()));
create policy "testimonials approved read" on public.testimonials for select using(moderation_status='approved');
create policy "testimonials own insert" on public.testimonials for insert with check(user_id=auth.uid() and exists(select 1 from public.consultations c where c.id=consultation_id and c.user_id=auth.uid() and c.status='completed'));

revoke all on function public.start_consultation(uuid,integer) from public,anon;
revoke all on function public.heartbeat_consultation(uuid) from public,anon;
revoke all on function public.close_consultation(uuid) from public,anon;
grant execute on function public.start_consultation(uuid,integer) to authenticated;
grant execute on function public.heartbeat_consultation(uuid) to authenticated;
grant execute on function public.close_consultation(uuid) to authenticated;

-- Private prompts are read by the Streamlit server using SUPABASE_SERVICE_ROLE_KEY.
-- Never grant this key to browser code and never commit it to GitHub.
