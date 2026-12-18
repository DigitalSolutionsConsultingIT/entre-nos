# Entre Nós — pacote completo para publicar

Esta pasta é a raiz da aplicação Streamlit. **Não carregue a pasta exterior do ZIP para o GitHub; carregue o conteúdo desta pasta para a raiz do repositório.**

## Instalação simples

1. No Windows, clique com o botão direito no ZIP e escolha **Extrair Tudo…**.
2. Abra a pasta extraída. Deve ver imediatamente `app.py`, `requirements.txt`, `core`, `views`, `assets` e `database`.
3. Copie esses ficheiros e pastas para a raiz do repositório GitHub `entre-nos`, substituindo os ficheiros antigos.
4. Confirme que `app.py` fica na raiz do GitHub, e não dentro de uma segunda pasta `entre_nos`.
5. Aguarde o Streamlit Cloud terminar o redeploy.

## Secrets obrigatórios no Streamlit Cloud

Em **Manage app → Settings → Secrets**, configure os valores reais do seu projeto:

```toml
SUPABASE_URL = "https://SEU-PROJETO.supabase.co"
SUPABASE_ANON_KEY = "SUA_CHAVE_PUBLICA"
SUPABASE_SECRET_KEY = "SUA_CHAVE_PRIVADA"
GROQ_API_KEY = "SUA_CHAVE_GROQ"
GROQ_MODEL = "MODELO_GROQ_ATUAL_DA_SUA_CONTA"
```

Pode usar `SUPABASE_SERVICE_ROLE_KEY` em vez de `SUPABASE_SECRET_KEY` se estiver a utilizar a chave service_role antiga. Não coloque chaves no GitHub nem as envie por mensagem.

## Registo sem emails de confirmação

O formulário cria o utilizador através do endpoint administrativo do Supabase Auth com `email_confirm=true` e, de seguida, inicia a sessão normal do utilizador. Assim, **os novos registos não precisam de receber nem abrir email de confirmação**. A autenticação e as palavras-passe continuam a ser geridas pelo Supabase Auth.

Isto exige a chave privada (`SUPABASE_SECRET_KEY` ou `SUPABASE_SERVICE_ROLE_KEY`) nos Secrets do Streamlit. Se a chave estiver ausente ou incorreta, a aplicação apresenta agora uma mensagem específica em vez do erro genérico anterior.

Contas que já existiam e ficaram por confirmar não são alteradas automaticamente. Para essas contas antigas, confirme o utilizador uma vez em **Supabase → Authentication → Users** ou utilize uma conta já confirmada.

## Base de dados

Este ZIP inclui os SQLs de esquema e migração existentes na pasta `database`. Como já tem uma base de dados com utilizadores, consultas e depoimentos, **não execute novamente o esquema inicial por cima dos dados existentes**. Não é necessária uma migração SQL adicional apenas para a alteração do registo nesta versão.

## Estrutura esperada

- `app.py` — entrada da aplicação
- `core/` — autenticação, Supabase, disponibilidade e motor de conversa
- `views/` — páginas em português, incluindo perfil individual e chat
- `assets/` — fotografias, identidade visual e local para a música
- `database/` — scripts SQL fornecidos

## Segurança

A palavra-passe nunca é guardada numa tabela própria; fica exclusivamente no Supabase Auth. A chave privada só é utilizada no servidor Streamlit. Se uma palavra-passe real apareceu numa captura de ecrã partilhada, altere-a.


V9 — PERSONALIDADE, ACOMPANHAMENTO E HORÁRIOS
1. Executar database/15_consultores_personalidade_horarios_v9.sql no Supabase SQL Editor.
2. Substituir o projeto pelo conteúdo deste ZIP no GitHub e aguardar o redeploy.
3. A migração atualiza apenas os 20 perfis identificados por slug e os respetivos horários semanais. Não apaga utilizadores, consultas, mensagens, depoimentos ou exceções de disponibilidade.
4. Os horários são blocos escalonados em Europe/Lisbon, sete dias por semana. A disponibilidade continua dependente de o consultor não estar ocupado numa consulta.
