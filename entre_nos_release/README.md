# Entre Nós — versão consolidada

Aplicação Streamlit + Supabase + Groq, com interface em português, navegação limpa, catálogo de 20 perfis, registo por email, conversas, histórico e depoimentos.

## O que mudou nesta versão

- Navegação controlada pela aplicação, com nomes em português. A navegação antiga (`app`, `about`, `account`, `auth`, `catalogue`, `consultation`, `home`, `testimonials`) deixa de ser usada.
- Registo com nome de apresentação, email e palavra-passe. Login exclusivamente por email e palavra-passe; não é pedido username.
- Correção do perfil para guardar o email de forma sincronizada com Supabase Auth.
- Migração para reparar as colunas da tabela `testimonials` utilizadas pela aplicação.
- Correção das 20 associações de fotografias e biografias.
- Horários individuais com turnos distribuídos durante a semana e alguns períodos ao fim de semana.
- Respostas com base no prompt individual e nos restantes campos metodológicos guardados na tabela `agents`.
- Tempos de resposta reduzidos para 8–20 segundos, para tornar os testes mais fluidos.
- Histórico das conversas e módulo público de depoimentos.
- Leitor de música na barra lateral. Coloque o seu ficheiro em `assets/audio/musica_entre_nos.mp3`. O leitor tenta recuperar a posição e o estado após atualizações; a reprodução automática pode ser bloqueada pelo navegador.

## 1. Antes de atualizar o GitHub

1. Descarregue uma cópia do repositório atual.
2. Extraia este ZIP.
3. Envie o conteúdo desta pasta para a raiz do repositório `entre-nos`.
4. Se existir uma antiga pasta `pages/` no GitHub, pode deixá-la: a aplicação usa `st.navigation` e passa a controlar a navegação. Para manter o repositório limpo, pode apagar os antigos ficheiros `.py` dessa pasta depois de confirmar que a nova versão abriu.
5. Não carregue `.env`, `secrets.toml`, chaves, tokens ou o ficheiro SQL privado de prompts para o GitHub.

## 2. Atualizar o Supabase sem apagar dados

No Supabase, abra **SQL Editor** e execute apenas:

1. `database/05_consolidacao_final.sql`
2. `database/03_seed_schedules.sql`

A migração 05 não elimina utilizadores, consultas, mensagens, depoimentos nem prompts. Corrige os campos do perfil e dos depoimentos, atualiza as biografias e associa as imagens existentes aos perfis correspondentes.

Se estiver a criar um projeto Supabase totalmente novo, a ordem é:

1. `database/01_schema_public.sql`
2. O seed privado dos 20 consultores, se já o tiver guardado localmente.
3. `database/03_seed_schedules.sql`
4. `database/05_consolidacao_final.sql`

Não volte a executar o esquema inicial por cima de uma base de dados já em utilização sem uma cópia de segurança.

## 3. Desativar a confirmação por email

Esta opção é configurada no painel Supabase, não por SQL:

1. Abra **Authentication**.
2. Entre em **Providers** e selecione **Email**.
3. Desative **Confirm email** (a designação pode variar ligeiramente na interface).
4. Guarde as alterações.

Depois disso, os novos registos devem devolver uma sessão e permitir entrar diretamente com email e palavra-passe.

**Contas antigas ainda não confirmadas:** desativar a opção não garante que todas as contas já criadas fiquem automaticamente confirmadas. Abra **Authentication → Users**, selecione apenas a conta de teste pretendida e use a ação de confirmação disponibilizada pelo painel. Não partilhe a palavra-passe nem a chave de serviço.

## 4. Streamlit Cloud — Secrets

Em **Manage app → Settings → Secrets**, configure as quatro chaves privadas e o modelo Groq:

```toml
SUPABASE_URL = "https://SEU-PROJETO.supabase.co"
SUPABASE_ANON_KEY = "A_SUA_CHAVE_ANON_PUBLIC"
SUPABASE_SECRET_KEY (ou SUPABASE_SERVICE_ROLE_KEY) = "A_SUA_CHAVE_SERVICE_ROLE"
GROQ_API_KEY = "A_SUA_CHAVE_GROQ"
GROQ_MODEL = "MODELO_GROQ_ATUAL_DA_SUA_CONTA"
```

- `SUPABASE_URL` deve ser apenas a URL base, sem `/rest/v1/` e sem barra final.
- A chave `SERVICE_ROLE` e a chave Groq ficam apenas nos Secrets do Streamlit.
- Nunca coloque estas chaves no GitHub, em imagens, em mensagens ou no código Python.
- Se o modelo Groq deixar de estar disponível na sua conta, altere apenas `GROQ_MODEL` para o identificador exato do modelo que já selecionou e que esteja ativo na sua conta Groq.

## 5. Música

Coloque a música de que tem direitos em:

`assets/audio/musica_entre_nos.mp3`

O leitor aparece na barra lateral em todas as páginas. O navegador pode bloquear a reprodução automática; a pessoa terá de carregar em reproduzir uma primeira vez. A aplicação tenta recuperar a posição após uma atualização, mas nenhum leitor embutido consegue garantir reprodução ininterrupta em todos os browsers e em todas as atualizações do Streamlit.

## 6. Verificações após o deploy

- [ ] A página abre sem erro de configuração.
- [ ] A barra lateral apresenta apenas páginas em português.
- [ ] O catálogo mostra os 20 consultores e as fotografias correspondentes.
- [ ] Pelo menos os consultores dentro do horário e sem sessão ativa aparecem como disponíveis.
- [ ] É possível criar uma conta sem confirmação por email, depois de alterar o Provider Email no Supabase.
- [ ] É possível entrar usando apenas email e palavra-passe.
- [ ] Uma consulta cria uma linha em `consultations` e as mensagens em `messages`.
- [ ] A resposta usa o prompt e os campos de metodologia do consultor na tabela `agents`.
- [ ] Ao terminar, o consultor fica livre.
- [ ] O histórico mostra apenas conversas da própria conta.
- [ ] Um depoimento fica pendente e só aparece publicamente depois de aprovado.
- [ ] A música aparece na barra lateral e pode ser iniciada manualmente.

## Segurança e limites

As palavras-passe são geridas exclusivamente pelo Supabase Auth. A chave service-role é usada apenas no servidor Streamlit para ler prompts privados e processar mensagens. As políticas RLS limitam o acesso dos utilizadores às suas próprias conversas e mensagens. Os perfis de conversa são personagens construídas para este projeto; não devem ser apresentados como pessoas concretas ou como profissionais de saúde. O espaço é gratuito e complementar, não substitui apoio médico, psicológico, jurídico ou serviços de emergência.

## Limitação de validação

O pacote foi revisto e validado localmente quanto à estrutura, imports e sintaxe Python. Não é possível confirmar o login, as permissões RLS, a disponibilidade real nem as respostas Groq sem executar os ficheiros SQL e testar com as credenciais do projeto Supabase/Groq do proprietário.

## Correção v3 — abertura e retoma de conversas

- A página de conversa valida o identificador e confirma que a consulta pertence ao utilizador autenticado antes de a abrir.
- A leitura da consulta foi separada do carregamento do perfil privado do consultor, para tornar o diagnóstico claro quando falta a chave de serviço.
- O botão de início normaliza o identificador devolvido pelo RPC; a opção de retoma também repõe o consultor selecionado.
- Se uma consulta já não estiver ativa, a página informa e encaminha para o histórico, em vez de ficar presa num ecrã vazio.
- Foi substituído o retrato incorreto de Pai Benedito das Almas por um retrato masculino coerente com o perfil.

Esta correção é de código e ficheiros estáticos. **Não é necessário executar novamente o SQL**. Mantêm-se necessários os Secrets `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SECRET_KEY (ou SUPABASE_SERVICE_ROLE_KEY)`, `GROQ_API_KEY` e `GROQ_MODEL`.


## Correção de consultas únicas e registo sem email de confirmação

Esta versão aceita `SUPABASE_SECRET_KEY` (chave privada atual do Supabase) ou a variável antiga `SUPABASE_SERVICE_ROLE_KEY`. A chave privada é usada apenas no servidor para carregar prompts privados e criar utilizadores já confirmados. Nunca a coloques no código nem no browser.

Antes de publicar esta versão, executa `database/07_fix_single_consultation_and_start.sql` no SQL Editor do Supabase. A função `start_consultation` passa a recuperar a consulta ativa do mesmo consultor, impedir consultas paralelas e libertar sessões abandonadas após cinco minutos. Consultas concluídas continuam apenas no histórico e nunca são reabertas automaticamente.

O registo desta versão usa a API administrativa do Supabase para criar a conta com `email_confirm=true`, evitando o email automático de confirmação. A conta é depois autenticada normalmente pela chave pública. Isto exige que `SUPABASE_SECRET_KEY` esteja configurada corretamente nos Secrets do Streamlit.

Nota: fechar o separador do browser não permite ao Streamlit detetar o fecho no mesmo instante. A sessão abandonada é libertada quando o heartbeat deixa de chegar e o prazo de cinco minutos expira, ou na próxima tentativa de iniciar uma consulta.


## Correção de entrada no chat (migração 08)

A migração `database/08_chat_without_service_role_and_fresh_consultation.sql` remove a dependência da chave privada Supabase no fluxo do chat. As configurações privadas do consultor são devolvidas por RPC apenas quando o utilizador autenticado é dono de uma consulta ativa. A reivindicação e gravação das respostas também são feitas por RPC com validação de propriedade. Cada clique em «Iniciar conversa» encerra uma eventual consulta ativa anterior do próprio utilizador (mantendo o histórico) e cria uma nova consulta; não reabre conversas concluídas.

Executar a migração 08 no SQL Editor do Supabase. O chat continua a exigir `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `GROQ_API_KEY` e `GROQ_MODEL`. A chave privada deixa de ser necessária para ler prompts ou processar mensagens.
