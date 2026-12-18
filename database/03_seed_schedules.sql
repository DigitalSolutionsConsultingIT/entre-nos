-- Horários iniciais individuais. 0=domingo, 1=segunda ... 6=sábado.
-- São valores de arranque editáveis no Supabase; confirme-os antes de publicar.
with defaults(slug,weekdays,start_at,end_at) as (
 values
 ('vo-benedita',array[1,2,3,4,5],time '09:00',time '13:00'),
 ('cigana-rosalinda',array[1,2,3,4,5],time '14:00',time '22:00'),
 ('pai-joaquim',array[1,2,3,4,5],time '10:00',time '18:00'),
 ('irma-celestina',array[1,2,3,4,5],time '08:00',time '14:00'),
 ('mestre-orion',array[1,2,3,4,5],time '18:00',time '23:00'),
 ('vo-maria-das-dores',array[1,2,3,4,5],time '07:00',time '12:00'),
 ('anjo-gabriel',array[1,2,3,4,5],time '10:00',time '18:00'),
 ('bruxa-zahara',array[1,2,3,4,5],time '16:00',time '23:00'),
 ('medium-sebastiao',array[1,2,3,4,5],time '09:00',time '15:00'),
 ('astralina',array[1,2,3,4,5],time '12:00',time '20:00'),
 ('madrinha-fatima',array[1,2,3,4,5],time '13:00',time '19:00'),
 ('sibila-da-lua',array[1,2,3,4,5],time '17:00',time '23:00'),
 ('pai-benedito',array[1,2,3,4,5],time '08:00',time '14:00'),
 ('dona-amelia',array[1,2,3,4,5],time '09:00',time '16:00'),
 ('mago-vesper',array[1,2,3,4,5],time '18:00',time '23:00'),
 ('estrela-de-maria',array[1,2,3,4,5],time '10:00',time '17:00'),
 ('clarividente-valerio',array[1,2,3,4,5],time '14:00',time '21:00'),
 ('maria-navalha',array[1,2,3,4,5],time '20:00',time '23:59'),
 ('frei-tomas',array[1,2,3,4,5],time '08:00',time '14:00'),
 ('senhora-das-estrelas',array[1,2,3,4,5],time '15:00',time '22:00')
)
insert into public.agent_schedules(agent_id,weekday,start_time,end_time,timezone)
select a.id,d2.wd,d.start_at,d.end_at,'Europe/Lisbon'
from defaults d join public.agents a on a.slug=d.slug
cross join lateral unnest(d.weekdays) as d2(wd)
on conflict(agent_id,weekday,start_time,end_time) do nothing;
