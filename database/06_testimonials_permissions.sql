-- Entre Nós: permissões dos depoimentos por consulta concluída ou encerrada por inatividade.
-- Executar uma vez no SQL Editor do Supabase.
drop policy if exists testimonials_insert_own_completed on public.testimonials;
create policy testimonials_insert_own_completed on public.testimonials
  for insert with check (
    user_id = auth.uid()
    and exists (
      select 1 from public.consultations c
      where c.id = consultation_id
        and c.user_id = auth.uid()
        and c.status in ('completed','interrupted')
        and c.agent_id = testimonials.agent_id
    )
  );
grant select(id, consultation_id, display_name, rating, body, created_at, agent_id, agent_reply, moderation_status)
  on public.testimonials to authenticated;
grant insert(consultation_id, user_id, agent_id, display_name, rating, body, moderation_status)
  on public.testimonials to authenticated;
