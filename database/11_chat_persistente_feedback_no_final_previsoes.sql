-- ENTRE NÓS | Chat persistente, depoimento apenas no fim e leituras temporais por consultor
-- Executar uma vez no Supabase SQL Editor depois das migrações 01 a 10.
-- Não apaga consultas, mensagens, perfis nem depoimentos existentes.
begin;

-- 1) Registar a decisão de feedback. Se a pessoa saltar, não volta a ser convidada nesta consulta.
alter table public.consultations
  add column if not exists feedback_decision_at timestamptz,
  add column if not exists feedback_skipped_at timestamptz;

-- 2) Configuração de leitura temporal específica por consultor.
alter table public.agents
  add column if not exists temporal_reading_config jsonb not null default '{}'::jsonb;

update public.agents
set temporal_reading_config = jsonb_build_object(
  'method', 'Tarot simbólico e leitura de tendências',
  'horizons', jsonb_build_array(
    jsonb_build_object('label','Curto prazo','window','2 a 6 semanas','focus','movimentos próximos, conversas e decisões imediatas'),
    jsonb_build_object('label','Médio prazo','window','2 a 4 meses','focus','desenvolvimento de situações e escolhas'),
    jsonb_build_object('label','Mais adiante','window','4 a 8 meses','focus','tendências condicionadas às decisões e circunstâncias')
  ),
  'rules', jsonb_build_array(
    'Apresenta uma janela temporal e não uma data exata garantida.',
    'Distingue claramente símbolo, interpretação, possibilidade e facto conhecido.',
    'Explica que decisões pessoais e acontecimentos externos podem alterar o rumo.',
    'Não inventa percentagens, certezas, acontecimentos, gravidez, doença, morte ou pensamentos de terceiros.',
    'Quando não há base simbólica suficiente, diz isso com honestidade.'
  )
)
where slug ilike '%rosalinda%';

update public.agents
set temporal_reading_config = jsonb_build_object(
  'method', 'Leitura intuitiva e simbólica de ciclos e possibilidades',
  'horizons', jsonb_build_array(
    jsonb_build_object('label','Curto prazo','window','0 a 4 semanas','focus','sinais próximos, decisões e conversas em aberto'),
    jsonb_build_object('label','Médio prazo','window','1 a 3 meses','focus','evolução provável de temas já presentes'),
    jsonb_build_object('label','Mais adiante','window','3 a 6 meses','focus','cenários possíveis e fatores que os podem modificar')
  ),
  'rules', jsonb_build_array(
    'Não afirma clarividência factual nem acesso ao futuro como certeza.',
    'Apresenta hipóteses condicionais, com os fatores que podem alterar cada cenário.',
    'Não atribui pensamentos ou intenções a pessoas ausentes.',
    'Não inventa percentagens ou datas exatas sem fundamento.',
    'Convida a pessoa a refletir sobre escolhas concretas e sinais observáveis.'
  )
)
where slug ilike '%valerio%';

update public.agents
set temporal_reading_config = jsonb_build_object(
  'method', 'Runas e interpretação simbólica de ciclos',
  'horizons', jsonb_build_array(
    jsonb_build_object('label','Primeiro ciclo','window','4 a 8 semanas','focus','mudanças próximas, obstáculos e oportunidades'),
    jsonb_build_object('label','Segundo ciclo','window','2 a 5 meses','focus','consequências possíveis de escolhas atuais'),
    jsonb_build_object('label','Terceiro ciclo','window','5 a 9 meses','focus','tendências de longo prazo e condições necessárias')
  ),
  'rules', jsonb_build_array(
    'Explica o significado simbólico das runas sem apresentar a leitura como destino inevitável.',
    'Usa janelas temporais aproximadas e condicionais, nunca promessas ou datas garantidas.',
    'Identifica o que depende das escolhas da pessoa e o que permanece fora do seu controlo.',
    'Não inventa factos, percentagens, diagnósticos ou intenções de terceiros.',
    'Se a pergunta não permitir uma leitura responsável, explica o limite e pede uma clarificação.'
  )
)
where slug ilike '%vesper%';

-- 3) RPC para obter o perfil privado, incluindo as parametrizações temporais.
create or replace function public.get_consultation_agent_config(p_consultation_id uuid)
returns jsonb language plpgsql security definer set search_path=public as $$
declare v_config jsonb;
begin
  if auth.uid() is null then raise exception 'É necessário iniciar sessão.'; end if;
  select jsonb_build_object(
    'id',a.id,'slug',a.slug,'name',a.name,'age',a.age,'biography',a.biography,
    'specialties',a.specialties,'image_path',a.image_path,'system_prompt',a.system_prompt,
    'consultation_methodology',a.consultation_methodology,'opening_message',a.opening_message,
    'information_to_collect',a.information_to_collect,'sensitivity_rules',a.sensitivity_rules,
    'interpretation_style',a.interpretation_style,'closing_methodology',a.closing_methodology,
    'temporal_reading_config',a.temporal_reading_config,
    'language_code',a.language_code,'min_response_chars',a.min_response_chars,
    'max_response_chars',a.max_response_chars,
    'initial_message_delay_seconds',a.initial_message_delay_seconds,
    'min_response_delay_seconds',a.min_response_delay_seconds,
    'max_response_delay_seconds',a.max_response_delay_seconds,
    'temperature',a.temperature,'max_history_messages',a.max_history_messages
  ) into v_config
  from public.consultations c join public.agents a on a.id=c.agent_id
  where c.id=p_consultation_id and c.user_id=auth.uid() and c.status='active';
  if v_config is null then raise exception 'Consulta ativa não encontrada para esta conta.'; end if;
  return v_config;
end; $$;

-- 4) Recuperar uma resposta que ficou em processing após reinício do Streamlit.
create or replace function public.claim_due_agent_message(p_message_id bigint)
returns jsonb language plpgsql security definer set search_path=public as $$
declare v_message jsonb;
begin
  if auth.uid() is null then raise exception 'É necessário iniciar sessão.'; end if;
  update public.messages m set status='processing'
  where m.id=p_message_id and m.sender='agent'
    and ((m.status='pending' and (m.scheduled_for is null or m.scheduled_for<=now()))
      or (m.status='processing' and m.created_at < now()-interval '45 seconds'))
    and exists(select 1 from public.consultations c
      where c.id=m.consultation_id and c.user_id=auth.uid() and c.status='active')
  returning to_jsonb(m) into v_message;
  return v_message;
end; $$;

-- 5) Não permitir publicar depoimentos fora do momento apresentado ao terminar a consulta.
-- Remove a política antiga de inserção direta; a publicação passa a ser atómica por RPC.
drop policy if exists testimonials_insert_own_completed on public.testimonials;
revoke insert on public.testimonials from anon, authenticated;
revoke insert (consultation_id,user_id,agent_id,display_name,rating,body) on public.testimonials from authenticated;

create or replace function public.publish_consultation_testimonial(
  p_consultation_id uuid, p_rating integer, p_body text, p_display_name text default 'Visitante'
)
returns uuid language plpgsql security definer set search_path=public as $$
declare v_user uuid:=auth.uid(); v_agent uuid; v_id uuid;
begin
  if v_user is null then raise exception 'Inicie sessão para publicar.'; end if;
  if p_rating<1 or p_rating>5 then raise exception 'Classificação inválida.'; end if;
  if char_length(trim(coalesce(p_body,'')))<5 or char_length(p_body)>1200 then raise exception 'O comentário deve ter entre 5 e 1200 caracteres.'; end if;
  select agent_id into v_agent from public.consultations
   where id=p_consultation_id and user_id=v_user and status='completed'
     and feedback_decision_at is null and feedback_skipped_at is null
   for update;
  if v_agent is null then raise exception 'Esta consulta já não permite um depoimento.'; end if;
  insert into public.testimonials(consultation_id,user_id,agent_id,display_name,rating,body,moderation_status)
  values(p_consultation_id,v_user,v_agent,coalesce(nullif(trim(p_display_name),''),'Visitante'),p_rating,trim(p_body),'approved')
  returning id into v_id;
  update public.consultations set feedback_decision_at=now() where id=p_consultation_id;
  return v_id;
end; $$;

create or replace function public.skip_consultation_testimonial(p_consultation_id uuid)
returns boolean language plpgsql security definer set search_path=public as $$
declare v_count integer;
begin
  if auth.uid() is null then raise exception 'Inicie sessão para continuar.'; end if;
  update public.consultations set feedback_decision_at=now(),feedback_skipped_at=now()
   where id=p_consultation_id and user_id=auth.uid() and status='completed'
     and feedback_decision_at is null and feedback_skipped_at is null
     and not exists(select 1 from public.testimonials t where t.consultation_id=p_consultation_id);
  get diagnostics v_count=row_count;
  return v_count=1;
end; $$;

revoke all on function public.get_consultation_agent_config(uuid) from public,anon;
revoke all on function public.claim_due_agent_message(bigint) from public,anon;
revoke all on function public.publish_consultation_testimonial(uuid,integer,text,text) from public,anon;
revoke all on function public.skip_consultation_testimonial(uuid) from public,anon;
grant execute on function public.get_consultation_agent_config(uuid) to authenticated;
grant execute on function public.claim_due_agent_message(bigint) to authenticated;
grant execute on function public.publish_consultation_testimonial(uuid,integer,text,text) to authenticated;
grant execute on function public.skip_consultation_testimonial(uuid) to authenticated;

commit;
