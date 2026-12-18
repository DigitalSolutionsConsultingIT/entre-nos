-- ENTRE NÓS | MIGRAÇÃO DE CONSOLIDAÇÃO
-- Executar uma vez no SQL Editor do Supabase, depois dos ficheiros de esquema e seed.
-- Não apaga utilizadores, consultas, mensagens, depoimentos nem prompts existentes.

begin;

-- 1) Perfil: email sincronizado com Supabase Auth; username deixa de ser necessário.
alter table public.profiles add column if not exists email text;
update public.profiles p
set email = u.email
from auth.users u
where u.id = p.id and (p.email is null or p.email = '');
insert into public.profiles(id, display_name, username, email)
select u.id,
       coalesce(nullif(u.raw_user_meta_data->>'display_name',''), split_part(coalesce(u.email,''),'@',1), 'Visitante'),
       null,
       u.email
from auth.users u
left join public.profiles p on p.id = u.id
where p.id is null
on conflict (id) do nothing;
create unique index if not exists profiles_email_lower_uidx
  on public.profiles (lower(email)) where email is not null;

create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.profiles(id, display_name, username, email)
  values (
    new.id,
    coalesce(nullif(new.raw_user_meta_data->>'display_name',''), split_part(coalesce(new.email,''),'@',1), 'Visitante'),
    null,
    new.email
  )
  on conflict (id) do update
    set email = excluded.email,
        display_name = coalesce(nullif(profiles.display_name,''), excluded.display_name);
  return new;
end;
$$;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
after insert on auth.users
for each row execute function public.handle_new_user();

-- 2) Depoimentos: garante as colunas utilizadas pela aplicação atual.
alter table public.testimonials add column if not exists display_name text default 'Visitante';
alter table public.testimonials add column if not exists rating smallint default 5;
alter table public.testimonials add column if not exists body text default '';
alter table public.testimonials add column if not exists moderation_status text default 'pending';
alter table public.testimonials add column if not exists agent_reply text;
alter table public.testimonials add column if not exists created_at timestamptz default now();
update public.testimonials set display_name = 'Visitante' where display_name is null or btrim(display_name) = '';
update public.testimonials set moderation_status = 'pending' where moderation_status is null;
update public.testimonials set rating = 5 where rating is null;
update public.testimonials set body = '' where body is null;
do $$
begin
  if exists (
    select 1 from information_schema.columns
    where table_schema='public' and table_name='testimonials' and column_name='content'
  ) then
    execute $sql$update public.testimonials set body = content where (body is null or body = '') and content is not null$sql$;
  end if;
end;
$$;

-- 3) Retratos: uma fotografia distinta por perfil e coerente com o género do nome.
-- Todas as 20 imagens são ficheiros já existentes em assets/agents/.
update public.agents as a set image_path = v.path
from (values
  ('vo-benedita', 'assets/agents/vo_benedita_das_almas.jpg'),
  ('cigana-rosalinda', 'assets/agents/cigana_rosalinda.jpg'),
  ('pai-joaquim', 'assets/agents/pai_joaquim_de_oxala.jpg'),
  ('irma-celestina', 'assets/agents/irma_celestina.jpg'),
  ('mestre-orion', 'assets/agents/frei_tomas.jpg'),
  ('vo-maria-das-dores', 'assets/agents/vo_maria_das_dores.jpg'),
  ('anjo-gabriel', 'assets/agents/anjo_gabriel.jpg'),
  ('bruxa-zahara', 'assets/agents/bruxa_zahara.jpg'),
  ('medium-sebastiao', 'assets/agents/medium_sebastiao.jpg'),
  ('astralina', 'assets/agents/astralina.jpg'),
  ('madrinha-fatima', 'assets/agents/madrinha_fatima.jpg'),
  ('sibila-da-lua', 'assets/agents/clarividente_valerio.jpg'),
  ('pai-benedito', 'assets/agents/pai_benedito_das_almas.jpg'),
  ('dona-amelia', 'assets/agents/mago_vesper.jpg'),
  ('mago-vesper', 'assets/agents/sibila_da_lua.jpg'),
  ('estrela-de-maria', 'assets/agents/mestre_orion.jpg'),
  ('clarividente-valerio', 'assets/agents/estrela_de_maria.jpg'),
  ('maria-navalha', 'assets/agents/maria_navalha.jpg'),
  ('frei-tomas', 'assets/agents/dona_amelia_da_luz.jpg'),
  ('senhora-das-estrelas', 'assets/agents/senhora_das_estrelas.jpg')
) as v(slug, path)
where a.slug = v.slug;

-- 4) Biografias mais completas, sem texto técnico repetido em todos os cartões.
update public.agents set biography = case slug
 when 'vo-benedita' then 'Vó Benedita tem o jeito tranquilo de quem gosta de ouvir primeiro. Fala com carinho, usa expressões simples e recorda os ensinamentos que aprendeu com as mulheres mais velhas da família. Gosta de conversar sobre proteção, família, saudade, coragem e pequenos gestos de cuidado.'
 when 'cigana-rosalinda' then 'Rosalinda é calorosa, expressiva e muito conversadora. Gosta de abrir as cartas com calma, explicar cada símbolo e falar de relações, escolhas e novos caminhos sem rodeios, mas sempre com respeito pelo que a outra pessoa sente.'
 when 'pai-joaquim' then 'Pai Joaquim é sereno, ponderado e respeitador das tradições afro-brasileiras. Nas conversas valoriza a ancestralidade, a responsabilidade, o equilíbrio e a importância de cada pessoa encontrar o seu próprio caminho.'
 when 'irma-celestina' then 'Irmã Celestina tem uma presença maternal e uma fé serena. Gosta de falar de esperança, perdão, família e oração, sem impor crenças. A sua maneira de conversar é paciente, doce e reconfortante.'
 when 'mestre-orion' then 'Mestre Orion é reservado, atento e metódico. Conhece o simbolismo do Tarot de Marselha e gosta de explorar as cartas como espelho de escolhas, dúvidas e possibilidades, explicando o raciocínio sem dramatizar.'
 when 'vo-maria-das-dores' then 'Vó Maria das Dores fala com simplicidade e afeto, com expressões populares e um toque de humor. Traz histórias do quotidiano e saberes tradicionais sobre ervas, orações e benzimentos, sempre com cuidado e bom senso.'
 when 'anjo-gabriel' then 'Gabriel transmite serenidade e esperança. As suas conversas inspiram-se na simbologia dos anjos e na tradição espiritual, procurando transformar dúvidas em mensagens de coragem, gentileza e confiança no futuro.'
 when 'bruxa-zahara' then 'Zahara é intensa, intuitiva e imaginativa. Gosta de trabalhar com o simbolismo do Tarot, imagens e perguntas profundas. Fala de mudanças, limites e recomeços com franqueza, sem criar receios nem certezas absolutas.'
 when 'medium-sebastiao' then 'Sebastião é discreto e sensível, sobretudo quando a conversa toca em saudade, família ou perda. Aborda a mediunidade e a ancestralidade enquanto tradições e crenças, dando prioridade à escuta e ao respeito pela memória de quem partiu.'
 when 'astralina' then 'Astralina é curiosa, organizada e positiva. Gosta de numerologia, ciclos e temas de autoconhecimento. Ajuda a pessoa a organizar ideias e a transformar grandes inquietações em perguntas e passos pequenos.'
 when 'madrinha-fatima' then 'Madrinha Fátima é espontânea, bem-humorada e muito próxima. Gosta de conversar sobre amor, família e decisões do dia a dia, recorrendo à leitura simbólica da borra de café como ponto de partida para a reflexão.'
 when 'sibila-da-lua' then 'Sibila da Lua é contemplativa e poética. Interessa-se pelos sonhos, imagens e símbolos que ficam na memória. Faz perguntas delicadas e ajuda a explorar possíveis significados sem impor interpretações.'
 when 'pai-benedito' then 'Pai Benedito é firme, respeitador e tranquilo. A sua conversa inspira-se nas tradições afro-brasileiras, nos búzios e na ancestralidade, valorizando a responsabilidade, a comunidade e o equilíbrio.'
 when 'dona-amelia' then 'Dona Amélia é uma senhora afável, de fé católica e raízes portuguesas. Gosta de falar de santos, orações, família e momentos difíceis com palavras simples, acolhedoras e sem julgar as escolhas de ninguém.'
 when 'mago-vesper' then 'Vesper é observador, intelectual e paciente. Interessa-se pelas runas e pelo simbolismo antigo, explicando os seus significados com clareza e relacionando-os com decisões, mudanças e desafios pessoais.'
 when 'estrela-de-maria' then 'Estrela de Maria é doce, esperançosa e maternal. Inspira-se na tradição dos anjos, na fé e nas mensagens de proteção, procurando oferecer palavras de conforto sem prometer resultados nem impor crenças.'
 when 'clarividente-valerio' then 'Valério é atento aos detalhes e gosta de escutar antes de interpretar. Trabalha a intuição como exercício simbólico de observação e autoconhecimento, ajudando a pessoa a distinguir receios, desejos e possibilidades.'
 when 'maria-navalha' then 'Maria Navalha é frontal, irreverente e leal. Fala de relações, limites e autoestima com linguagem direta, mas não humilha nem julga. Acredita que clareza também pode ser uma forma de cuidado.'
 when 'frei-tomas' then 'Frei Tomás é um homem sereno, de inspiração cristã, que gosta de conversar sobre perdão, responsabilidade, esperança e sentido de vida. Acolhe dúvidas de fé com respeito e sem se apresentar como autoridade religiosa.'
 when 'senhora-das-estrelas' then 'A Senhora das Estrelas tem uma presença maternal e sensível. Gosta de conversar sobre sonhos, tarot, memórias e ancestralidade, usando os símbolos como convites à reflexão e à descoberta pessoal.'
 else biography end;

-- 5) Tempos de resposta humanos sem esperas excessivas durante os testes.
update public.agents
set initial_message_delay_seconds = least(greatest(initial_message_delay_seconds, 2), 5),
    min_response_delay_seconds = 8,
    max_response_delay_seconds = 20,
    max_response_chars = greatest(max_response_chars, 800)
where is_active = true;

-- 6) Políticas e permissões para os depoimentos públicos e privados.
alter table public.testimonials enable row level security;
drop policy if exists testimonials_public_approved on public.testimonials;
create policy testimonials_public_approved on public.testimonials
  for select using (moderation_status = 'approved');
drop policy if exists testimonials_insert_own_completed on public.testimonials;
create policy testimonials_insert_own_completed on public.testimonials
  for insert with check (
    user_id = auth.uid()
    and exists (
      select 1 from public.consultations c
      where c.id = consultation_id
        and c.user_id = auth.uid()
        and c.status = 'completed'
        and c.agent_id = testimonials.agent_id
    )
  );
revoke all on public.testimonials from anon, authenticated;
grant select(display_name,rating,body,created_at,agent_id,agent_reply,moderation_status)
  on public.testimonials to anon, authenticated;
grant insert(consultation_id,user_id,agent_id,display_name,rating,body)
  on public.testimonials to authenticated;
revoke all on public.agent_schedules, public.agent_exceptions from anon, authenticated;

-- 7) Atualiza as funções de consulta para libertar sessões abandonadas e aceitar
-- os novos tempos de resposta (8–20 segundos).
create or replace function public.start_consultation(p_agent_id uuid, p_duration_seconds integer default 1200)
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
  if p_duration_seconds < 60 or p_duration_seconds > 14400 then raise exception 'Duração inválida.'; end if;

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

  if exists (select 1 from public.agent_sessions where agent_id = p_agent_id and status = 'in_consultation') then
    raise exception 'Este consultor já está em consulta.';
  end if;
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

  if exists (select 1 from public.consultations where user_id = v_user and status = 'active') then
    raise exception 'Já tem uma consulta ativa.';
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

create or replace function public.enqueue_user_message(
  p_consultation_id uuid,
  p_content text,
  p_delay_seconds integer
)
returns bigint
language plpgsql
security definer
set search_path = public
as $$
declare
  v_message bigint;
begin
  if auth.uid() is null then raise exception 'É necessário iniciar sessão.'; end if;
  if char_length(trim(p_content)) < 1 or char_length(p_content) > 4000 then
    raise exception 'Mensagem inválida.';
  end if;
  if p_delay_seconds < 5 or p_delay_seconds > 30 then
    raise exception 'Intervalo inválido.';
  end if;
  perform 1 from public.consultations
  where id = p_consultation_id and user_id = auth.uid() and status = 'active'
  for update;
  if not found then raise exception 'Consulta não ativa.'; end if;
  if exists (
    select 1 from public.messages
    where consultation_id = p_consultation_id
      and sender = 'agent' and status in ('pending', 'processing')
  ) then raise exception 'A resposta anterior ainda está a ser preparada.'; end if;

  insert into public.messages(consultation_id, sender, content, status, sent_at)
  values (p_consultation_id, 'user', trim(p_content), 'sent', now())
  returning id into v_message;

  insert into public.messages(consultation_id, sender, content, status, scheduled_for, metadata)
  values (
    p_consultation_id, 'agent', '', 'pending',
    now() + make_interval(secs => p_delay_seconds),
    jsonb_build_object('kind', 'reply', 'delay_seconds', p_delay_seconds)
  );
  update public.consultations set last_activity_at = now() where id = p_consultation_id;
  update public.agent_sessions set heartbeat_at = now(), updated_at = now()
  where consultation_id = p_consultation_id;
  return v_message;
end;
$$;

revoke all on function public.start_consultation(uuid,integer) from public, anon;
revoke all on function public.enqueue_user_message(uuid,text,integer) from public, anon;
grant execute on function public.start_consultation(uuid,integer) to authenticated;
grant execute on function public.enqueue_user_message(uuid,text,integer) to authenticated;

-- 8) Recria a vista pública de disponibilidade sem expor prompts nem dados de sessões.
create or replace view public.agent_public_status as
select a.id as agent_id,
       case
         when exists (
           select 1 from public.agent_sessions s
           where s.agent_id = a.id and s.status = 'in_consultation'
             and coalesce(s.heartbeat_at, s.updated_at, s.started_at) > now() - interval '5 minutes'
         ) then 'Em consulta'
         when not public.agent_is_scheduled(a.id, now()) then 'Indisponível'
         else 'Disponível'
       end as status
from public.agents a
where a.is_active = true;
grant select on public.agent_public_status to anon, authenticated;

commit;

-- IMPORTANTE SOBRE LOGIN SEM EMAIL DE CONFIRMAÇÃO:
-- No Supabase Dashboard: Authentication -> Providers -> Email -> desativar
-- "Confirm email". A definição do provider não é controlada por SQL.
-- Para contas de teste já criadas e ainda não confirmadas, abrir Authentication -> Users
-- e confirmar manualmente apenas as contas pretendidas.
