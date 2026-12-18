-- ENTRE NÓS | CORREÇÃO DE LOGIN POR NOME DE UTILIZADOR + PERFIS
-- Executar UMA VEZ no Supabase SQL Editor depois do schema e do seed inicial.

alter table public.profiles add column if not exists email text;

-- Recupera o email da conta que já foi criada em Authentication.
update public.profiles p
set email = u.email
from auth.users u
where u.id = p.id and (p.email is null or p.email='');

create unique index if not exists profiles_email_lower_uidx
on public.profiles (lower(email)) where email is not null;

create unique index if not exists profiles_username_lower_uidx
on public.profiles (lower(username)) where username is not null;

-- Atualiza o trigger para novos registos: guarda email e username no perfil.
create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path=public as $$
begin
  insert into public.profiles(id,display_name,username,email)
  values(
    new.id,
    coalesce(new.raw_user_meta_data->>'display_name',split_part(new.email,'@',1)),
    nullif(new.raw_user_meta_data->>'username',''),
    new.email
  )
  on conflict(id) do update set email=excluded.email;
  return new;
end;
$$;

-- Atualiza os perfis públicos sem a frase repetitiva e associa fotografias coerentes.
update public.agents set biography = case slug
 when 'vo-benedita' then 'Uma senhora acolhedora, de fala simples, ligada às orações e aos saberes populares.'
 when 'cigana-rosalinda' then 'Uma leitora de cartas calorosa, intuitiva e frontal, que gosta de conversar sem rodeios.'
 when 'pai-joaquim' then 'Um homem sereno e respeitador das tradições afro-brasileiras e da ancestralidade.'
 when 'irma-celestina' then 'Uma mulher de fé, maternal e serena, ligada às orações e à tradição cristã.'
 when 'mestre-orion' then 'Um homem reservado e culto, interessado no simbolismo do tarot e nas escolhas da vida.'
 when 'vo-maria-das-dores' then 'Uma senhora de raízes populares, conhecedora de orações, ervas e benzimentos tradicionais.'
 when 'anjo-gabriel' then 'Uma presença serena e esperançosa, ligada à tradição angelical e à fé.'
 when 'bruxa-zahara' then 'Uma mulher intuitiva e intensa, interessada no tarot e nos símbolos.'
 when 'medium-sebastiao' then 'Um homem sensível, sereno e atento às histórias de família e à ancestralidade.'
 when 'astralina' then 'Uma jovem organizada, interessada na numerologia e nos ciclos pessoais.'
 when 'madrinha-fatima' then 'Uma mulher popular e conversadora, ligada à leitura simbólica da borra de café.'
 when 'sibila-da-lua' then 'Uma mulher poética e reservada, interessada nos sonhos e nos seus símbolos.'
 when 'pai-benedito' then 'Um homem firme e respeitador das tradições afro-brasileiras.'
 when 'dona-amelia' then 'Uma senhora portuguesa de fé, ligada às orações e à tradição católica.'
 when 'mago-vesper' then 'Um homem intelectual e reservado, interessado nas runas e no simbolismo.'
 when 'estrela-de-maria' then 'Uma mulher doce e serena, ligada à fé, aos anjos e à esperança.'
 when 'clarividente-valerio' then 'Um homem observador e intuitivo, atento aos detalhes e às escolhas pessoais.'
 when 'maria-navalha' then 'Uma mulher frontal e irreverente, de conversa direta e sem julgamentos.'
 when 'frei-tomas' then 'Um homem de inspiração cristã, sereno e dedicado à reflexão e ao perdão.'
 when 'senhora-das-estrelas' then 'Uma senhora maternal e sensível, ligada ao tarot, aos sonhos e à ancestralidade.'
 else biography end;

update public.agents as a set image_path=v.path
from (values
('vo-benedita','assets/agents/vo_benedita_das_almas.jpg'),
('cigana-rosalinda','assets/agents/cigana_rosalinda.jpg'),
('pai-joaquim','assets/agents/pai_joaquim_de_oxala.jpg'),
('irma-celestina','assets/agents/irma_celestina.jpg'),
('mestre-orion','assets/agents/sibila_da_lua.jpg'),
('vo-maria-das-dores','assets/agents/vo_maria_das_dores.jpg'),
('anjo-gabriel','assets/agents/anjo_gabriel.jpg'),
('bruxa-zahara','assets/agents/bruxa_zahara.jpg'),
('medium-sebastiao','assets/agents/medium_sebastiao.jpg'),
('astralina','assets/agents/astralina.jpg'),
('madrinha-fatima','assets/agents/madrinha_fatima.jpg'),
('sibila-da-lua','assets/agents/mestre_orion.jpg'),
('pai-benedito','assets/agents/dona_amelia_da_luz.jpg'),
('dona-amelia','assets/agents/mago_vesper.jpg'),
('mago-vesper','assets/agents/estrela_de_maria.jpg'),
('estrela-de-maria','assets/agents/clarividente_valerio.jpg'),
('clarividente-valerio','assets/agents/frei_tomas.jpg'),
('maria-navalha','assets/agents/maria_navalha.jpg'),
('frei-tomas','assets/agents/dona_amelia_da_luz.jpg'),
('senhora-das-estrelas','assets/agents/senhora_das_estrelas.jpg')
) as v(slug,path)
where a.slug=v.slug;

-- Nota: login por username usa a chave service-role exclusivamente no servidor Streamlit.
