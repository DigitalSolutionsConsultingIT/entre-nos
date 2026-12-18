# Entre Nós — pacote consolidado

Aplicação Streamlit + Supabase + Groq, com interface em português, estrutura preparada para internacionalização, catálogo de 20 personagens, consultas, histórico e depoimentos.

## Conteúdo
- `app.py`: aplicação Streamlit com navegação única em português.
- `assets/agents/`: 20 imagens documentais aprovadas.
- `assets/branding/logo-entre-nos.svg`: logótipo.
- `assets/audio/`: local para colocar a sua música.
- `database/01_schema_public.sql`: estrutura principal e funções Supabase.
- Os prompts privados dos 20 consultores são entregues separadamente no pacote `entre_nos_sql_supabase_final.zip`; não os publique no GitHub.
- `database/03_seed_schedules.sql`: horários iniciais editáveis.
- `core/`: autenticação, Supabase, disponibilidade, motor Groq e agendamento.
- `pages/`: início, catálogo, depoimentos, conta, consulta e sobre.
- `locales/strings.json`: base para PT, EN, FR e ES.

## Instalação Supabase — ordem obrigatória
1. No Supabase, abrir SQL Editor.
2. Executar `database/01_schema_public.sql`.
3. No pacote SQL separado, executar `02_seed_agents_PRIVATE.sql` (ficheiro privado; não carregar para GitHub).
4. Executar `database/03_seed_schedules.sql`.
5. Em Authentication → Providers, ativar Email.
6. Confirmar que o utilizador criado recebe confirmação de email conforme a configuração pretendida.
7. Se for usar a administração, adicionar o seu UUID à tabela `admin_users` apenas através de SQL Editor.

## Streamlit Secrets
No Streamlit Cloud → Manage app → Settings → Secrets, colocar:
```toml
SUPABASE_URL = "https://SEU-PROJETO.supabase.co"
SUPABASE_ANON_KEY = "..."
SUPABASE_SERVICE_ROLE_KEY = "..."
GROQ_API_KEY = "..."
GROQ_MODEL = "llama-3.3-70b-versatile"
```
`SUPABASE_URL` é apenas a URL base, sem `/rest/v1/`.
Nunca colocar qualquer chave no GitHub. `SERVICE_ROLE` só é usada no servidor Streamlit.

## GitHub
Enviar o conteúdo desta pasta para o repositório ligado ao Streamlit. O `.gitignore` exclui `database/02_seed_agents_private.sql`, `.env` e `secrets.toml`.
Antes de fazer upload, confirmar que o ficheiro SQL privado não aparece nos ficheiros staged/commit.

## Música
Colocar o ficheiro de áudio de que tem direitos em:
`assets/audio/musica_entre_nos.mp3`
O player aparece na barra lateral. Os browsers podem bloquear autoplay; o visitante ativa a reprodução manualmente.

## Consultas
- Primeira mensagem do consultor: após 3 segundos.
- Respostas seguintes: intervalo aleatório entre 50 e 150 segundos.
- O tempo previsto é um temporizador indicativo; chegar a zero não encerra a consulta.
- A sessão só termina quando o utilizador escolhe “Terminar consulta”.
- A aplicação atualiza o chat a cada 2 segundos enquanto a consulta está aberta.

## Segurança e privacidade
- Palavras-passe geridas pelo Supabase Auth; nunca são guardadas na tabela `profiles`.
- RLS limita consultas e mensagens ao respetivo utilizador.
- A chave service-role é usada apenas pelo Python no servidor para ler os prompts e processar mensagens de sistema.
- Os perfis são personagens fictícias/virtuais; as biografias e experiências são ficcionais. A aplicação não deve sugerir que são pessoas humanas reais nem esconder essa informação se perguntarem.
- Não pedir nome completo ou data de nascimento por rotina. Recolher apenas o que for necessário e facultativo.
- Depoimentos são submetidos para moderação; nenhum depoimento é pré-preenchido ou inventado.

## Testes obrigatórios antes de abrir ao público
1. Executar os três SQL na ordem indicada.
2. Criar duas contas de teste diferentes.
3. Verificar que cada conta só vê o seu próprio histórico e mensagens.
4. Testar início de consulta e tentativa simultânea de ocupar o mesmo consultor.
5. Confirmar que a consulta continua depois de o temporizador chegar a zero.
6. Fechar consulta e confirmar libertação do consultor.
7. Enviar depoimento, confirmar que fica pendente e aprová-lo manualmente antes de publicar.
8. Testar uma consulta em horário ativo e fora de horário.
9. Confirmar funcionamento de áudio com e sem interação prévia.

## Limitações conhecidas desta entrega
Esta é uma base integrada de lançamento e precisa de validação no projeto Supabase real. A limpeza de sessões abandonadas (`release_stale_sessions`) deve ser executada por tarefa agendada segura (por exemplo, Supabase Cron/Edge Function); não é executada automaticamente por Streamlit. A moderação é feita inicialmente pelo painel do Supabase. O painel de administração gráfico e recuperação de palavra-passe por email podem ser acrescentados numa iteração seguinte.
