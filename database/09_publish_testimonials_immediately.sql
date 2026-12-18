-- ENTRE NOS | DEPOIMENTOS PUBLICADOS IMEDIATAMENTE
-- Executar no SQL Editor do Supabase.
-- Mantem a coluna moderation_status por compatibilidade, mas deixa de existir fila de revisao.

alter table public.testimonials
  alter column moderation_status set default 'approved';

update public.testimonials
set moderation_status = 'approved'
where moderation_status = 'pending';

-- Depoimentos de consultas concluidas ficam publicos imediatamente.
alter table public.testimonials enable row level security;
drop policy if exists testimonials_public_approved on public.testimonials;
drop policy if exists testimonials_public_all on public.testimonials;
create policy testimonials_public_all on public.testimonials
  for select using (true);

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

grant select(display_name,rating,body,created_at,agent_id,agent_reply,moderation_status,consultation_id,user_id)
  on public.testimonials to anon, authenticated;
grant insert(consultation_id,user_id,agent_id,display_name,rating,body,moderation_status)
  on public.testimonials to authenticated;
