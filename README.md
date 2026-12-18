# Entre Nós 🌿

Plataforma gratuita de escuta, partilha, reflexão e bem-estar.

## Stack
- Python + Streamlit
- Supabase Auth + PostgreSQL
- Groq API para gerar respostas
- GitHub + Streamlit Community Cloud

## Deploy
1. Executa `database/schema.sql` no SQL Editor do Supabase.
2. Em Streamlit Cloud → Manage app → Settings → Secrets, configura:
```toml
SUPABASE_URL = "https://PROJECT.supabase.co"
SUPABASE_ANON_KEY = "..."
SUPABASE_SERVICE_ROLE_KEY = "..."
GROQ_API_KEY = "..."
GROQ_MODEL = "openai/gpt-oss-120b"
```
3. `SUPABASE_URL` deve ser apenas o URL base, sem `/rest/v1/`.
4. `SUPABASE_SERVICE_ROLE_KEY` e `GROQ_API_KEY` são segredos de servidor. Nunca os publiques.
5. O `app.py` é o ponto de entrada. As páginas estão em `views/`, não em `pages/`, para evitar que Streamlit as publique como páginas automáticas.

## Perfis e prompts
A tabela `agents` guarda perfis públicos e `system_prompt` privado. As colunas privadas não são concedidas a `anon`/`authenticated`; o servidor Streamlit usa a service-role key para ler os prompts.

## Estado desta versão
Esta é uma base de desenvolvimento, não uma aplicação pronta para utilização pública. Antes de abrir consultas:
- Inserir os 20 perfis e prompts completos através de um processo privado.
- Carregar as 20 imagens finais aprovadas em `assets/agents/` e associar `image_path`.
- Implementar um worker fiável para executar respostas agendadas sem depender de refresh do browser.
- Implementar heartbeat automático, limpeza segura de sessões abandonadas e atualização em tempo real.
- Validar horários e exceções dentro da função transacional de reserva.
- Rever políticas RLS, moderação de testemunhos, consentimento, privacidade e retenção.
- Testar o fluxo com duas contas e duas sessões concorrentes.
- Rever o modelo Groq disponível e os limites da conta antes de publicar.

## Nota de bem-estar
O Entre Nós é um espaço complementar de reflexão e acolhimento. Não substitui acompanhamento médico, psicológico, jurídico ou serviços de emergência.
