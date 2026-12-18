-- ENTRE NÓS | MIGRAÇÃO OBRIGATÓRIA PARA O CHAT COM IA
-- Corrige a constraint que está a rejeitar o estado "processing".
-- O log de 18/12/2026 confirma o erro SQLSTATE 23514 em messages_status_check.
-- Executar uma vez no Supabase > SQL Editor, antes de testar novamente o chat.

begin;

alter table public.messages
  drop constraint if exists messages_status_check;

alter table public.messages
  add constraint messages_status_check
  check (status in ('pending', 'processing', 'sent', 'failed'));

create index if not exists messages_agent_pending_processing_idx
  on public.messages (consultation_id, scheduled_for)
  where sender = 'agent' and status in ('pending', 'processing');

commit;
