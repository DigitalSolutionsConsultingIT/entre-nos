-- ENTRE NÓS | Corrige o bloqueio do chat: a aplicação usa 'processing'
-- enquanto a IA prepara a resposta. A constraint antiga da base de dados
-- não aceitava esse estado e impedia qualquer resposta inicial ou seguinte.
-- Executar uma única vez no Supabase SQL Editor, depois das migrações anteriores.
begin;

alter table public.messages
  drop constraint if exists messages_status_check;

alter table public.messages
  add constraint messages_status_check
  check (status in ('pending', 'processing', 'sent', 'failed'));

-- Índice coerente com a procura de mensagens pendentes/em processamento.
create index if not exists messages_agent_pending_processing_idx
  on public.messages (consultation_id, scheduled_for)
  where sender = 'agent' and status in ('pending', 'processing');

commit;
