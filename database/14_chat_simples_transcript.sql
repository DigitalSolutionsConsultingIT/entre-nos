-- ENTRE NÓS | Chat simples e síncrono + transcrição integral
-- Executar uma única vez no Supabase SQL Editor.
-- Mantém consultas e mensagens existentes; não altera prompts nem agentes.
begin;

alter table public.consultations
  add column if not exists transcript_text text not null default '';

create or replace function public.append_consultation_message(
  p_consultation_id uuid,
  p_sender text,
  p_content text,
  p_metadata jsonb default '{}'::jsonb
)
returns boolean
language plpgsql
security definer
set search_path = public
as $$
declare
  v_user uuid := auth.uid();
  v_text text := trim(coalesce(p_content, ''));
begin
  if v_user is null then raise exception 'É necessário iniciar sessão.'; end if;
  if p_sender not in ('user','agent') then raise exception 'Tipo de mensagem inválido.'; end if;
  if v_text = '' or char_length(v_text) > 12000 then raise exception 'A mensagem está vazia ou excede o limite.'; end if;
  if not exists (
    select 1 from public.consultations
    where id = p_consultation_id and user_id = v_user and status = 'active'
  ) then raise exception 'Consulta ativa não encontrada para esta conta.'; end if;

  insert into public.messages(consultation_id, sender, content, status, sent_at, metadata)
  values (p_consultation_id, p_sender, v_text, 'sent', now(), coalesce(p_metadata, '{}'::jsonb));

  update public.consultations c
  set transcript_text = coalesce((
        select string_agg(
          case when m.sender = 'user' then 'UTILIZADOR' else 'CONSULTORA' end || ': ' || m.content,
          E'\n\n' order by m.created_at, m.id
        )
        from public.messages m
        where m.consultation_id = p_consultation_id and m.status = 'sent'
      ), ''),
      last_activity_at = now()
  where c.id = p_consultation_id and c.user_id = v_user;

  return true;
end;
$$;

revoke all on function public.append_consultation_message(uuid,text,text,jsonb) from public, anon;
grant execute on function public.append_consultation_message(uuid,text,text,jsonb) to authenticated;

-- Preenche transcrições das consultas antigas sem apagar o histórico.
update public.consultations c
set transcript_text = coalesce((
  select string_agg(
    case when m.sender = 'user' then 'UTILIZADOR' when m.sender = 'agent' then 'CONSULTORA' else 'SISTEMA' end || ': ' || m.content,
    E'\n\n' order by m.created_at, m.id
  ) from public.messages m where m.consultation_id = c.id and m.status = 'sent'
), '')
where coalesce(c.transcript_text, '') = '';

commit;
