-- ENTRE NÓS | HORÁRIOS INICIAIS INDIVIDUAIS
-- 0=domingo, 1=segunda ... 6=sábado. Fuso horário: Portugal continental.
-- Os horários são uma configuração inicial editável; pode alterá-los no Supabase.
with defaults(slug, weekday, start_at, end_at) as (
  values
  ('vo-benedita',1,time '09:00',time '13:00'),('vo-benedita',2,time '09:00',time '13:00'),('vo-benedita',3,time '09:00',time '13:00'),('vo-benedita',4,time '09:00',time '13:00'),('vo-benedita',5,time '09:00',time '13:00'),('vo-benedita',6,time '09:00',time '12:00'),
  ('cigana-rosalinda',1,time '14:00',time '22:00'),('cigana-rosalinda',2,time '14:00',time '22:00'),('cigana-rosalinda',3,time '14:00',time '22:00'),('cigana-rosalinda',4,time '14:00',time '22:00'),('cigana-rosalinda',5,time '14:00',time '22:00'),('cigana-rosalinda',6,time '15:00',time '23:00'),
  ('pai-joaquim',1,time '10:00',time '18:00'),('pai-joaquim',2,time '10:00',time '18:00'),('pai-joaquim',3,time '10:00',time '18:00'),('pai-joaquim',4,time '10:00',time '18:00'),('pai-joaquim',5,time '10:00',time '18:00'),
  ('irma-celestina',1,time '08:00',time '14:00'),('irma-celestina',2,time '08:00',time '14:00'),('irma-celestina',3,time '08:00',time '14:00'),('irma-celestina',4,time '08:00',time '14:00'),('irma-celestina',5,time '08:00',time '14:00'),('irma-celestina',0,time '09:00',time '12:00'),
  ('mestre-orion',1,time '18:00',time '23:00'),('mestre-orion',2,time '18:00',time '23:00'),('mestre-orion',3,time '18:00',time '23:00'),('mestre-orion',4,time '18:00',time '23:00'),('mestre-orion',5,time '18:00',time '23:00'),('mestre-orion',6,time '14:00',time '22:00'),
  ('vo-maria-das-dores',1,time '07:00',time '12:00'),('vo-maria-das-dores',2,time '07:00',time '12:00'),('vo-maria-das-dores',3,time '07:00',time '12:00'),('vo-maria-das-dores',4,time '07:00',time '12:00'),('vo-maria-das-dores',5,time '07:00',time '12:00'),
  ('anjo-gabriel',1,time '10:00',time '18:00'),('anjo-gabriel',2,time '10:00',time '18:00'),('anjo-gabriel',3,time '10:00',time '18:00'),('anjo-gabriel',4,time '10:00',time '18:00'),('anjo-gabriel',5,time '10:00',time '18:00'),('anjo-gabriel',6,time '10:00',time '14:00'),
  ('bruxa-zahara',1,time '16:00',time '23:00'),('bruxa-zahara',2,time '16:00',time '23:00'),('bruxa-zahara',3,time '16:00',time '23:00'),('bruxa-zahara',4,time '16:00',time '23:00'),('bruxa-zahara',5,time '16:00',time '23:00'),('bruxa-zahara',0,time '17:00',time '21:00'),
  ('medium-sebastiao',1,time '09:00',time '15:00'),('medium-sebastiao',2,time '09:00',time '15:00'),('medium-sebastiao',3,time '09:00',time '15:00'),('medium-sebastiao',4,time '09:00',time '15:00'),('medium-sebastiao',5,time '09:00',time '15:00'),
  ('astralina',1,time '12:00',time '20:00'),('astralina',2,time '12:00',time '20:00'),('astralina',3,time '12:00',time '20:00'),('astralina',4,time '12:00',time '20:00'),('astralina',5,time '12:00',time '20:00'),('astralina',6,time '10:00',time '14:00'),
  ('madrinha-fatima',1,time '13:00',time '19:00'),('madrinha-fatima',2,time '13:00',time '19:00'),('madrinha-fatima',3,time '13:00',time '19:00'),('madrinha-fatima',4,time '13:00',time '19:00'),('madrinha-fatima',5,time '13:00',time '19:00'),
  ('sibila-da-lua',1,time '17:00',time '23:00'),('sibila-da-lua',2,time '17:00',time '23:00'),('sibila-da-lua',3,time '17:00',time '23:00'),('sibila-da-lua',4,time '17:00',time '23:00'),('sibila-da-lua',5,time '17:00',time '23:00'),('sibila-da-lua',0,time '18:00',time '22:00'),
  ('pai-benedito',1,time '08:00',time '14:00'),('pai-benedito',2,time '08:00',time '14:00'),('pai-benedito',3,time '08:00',time '14:00'),('pai-benedito',4,time '08:00',time '14:00'),('pai-benedito',5,time '08:00',time '14:00'),
  ('dona-amelia',1,time '09:00',time '16:00'),('dona-amelia',2,time '09:00',time '16:00'),('dona-amelia',3,time '09:00',time '16:00'),('dona-amelia',4,time '09:00',time '16:00'),('dona-amelia',5,time '09:00',time '16:00'),('dona-amelia',0,time '09:00',time '12:00'),
  ('mago-vesper',1,time '18:00',time '23:00'),('mago-vesper',2,time '18:00',time '23:00'),('mago-vesper',3,time '18:00',time '23:00'),('mago-vesper',4,time '18:00',time '23:00'),('mago-vesper',5,time '18:00',time '23:00'),('mago-vesper',6,time '15:00',time '21:00'),
  ('estrela-de-maria',1,time '10:00',time '17:00'),('estrela-de-maria',2,time '10:00',time '17:00'),('estrela-de-maria',3,time '10:00',time '17:00'),('estrela-de-maria',4,time '10:00',time '17:00'),('estrela-de-maria',5,time '10:00',time '17:00'),
  ('clarividente-valerio',1,time '14:00',time '21:00'),('clarividente-valerio',2,time '14:00',time '21:00'),('clarividente-valerio',3,time '14:00',time '21:00'),('clarividente-valerio',4,time '14:00',time '21:00'),('clarividente-valerio',5,time '14:00',time '21:00'),('clarividente-valerio',6,time '14:00',time '19:00'),
  ('maria-navalha',1,time '20:00',time '23:59'),('maria-navalha',2,time '20:00',time '23:59'),('maria-navalha',3,time '20:00',time '23:59'),('maria-navalha',4,time '20:00',time '23:59'),('maria-navalha',5,time '20:00',time '23:59'),('maria-navalha',6,time '20:00',time '23:59'),
  ('frei-tomas',1,time '08:00',time '14:00'),('frei-tomas',2,time '08:00',time '14:00'),('frei-tomas',3,time '08:00',time '14:00'),('frei-tomas',4,time '08:00',time '14:00'),('frei-tomas',5,time '08:00',time '14:00'),
  ('senhora-das-estrelas',1,time '15:00',time '22:00'),('senhora-das-estrelas',2,time '15:00',time '22:00'),('senhora-das-estrelas',3,time '15:00',time '22:00'),('senhora-das-estrelas',4,time '15:00',time '22:00'),('senhora-das-estrelas',5,time '15:00',time '22:00'),('senhora-das-estrelas',0,time '16:00',time '20:00')
)
insert into public.agent_schedules(agent_id, weekday, start_time, end_time, timezone, enabled)
select a.id, d.weekday, d.start_at, d.end_at, 'Europe/Lisbon', true
from defaults d
join public.agents a on a.slug = d.slug
on conflict(agent_id, weekday, start_time, end_time) do update
set timezone = excluded.timezone, enabled = true;
