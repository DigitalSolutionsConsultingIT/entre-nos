# Entre Nós

Aplicação inicial em Streamlit + Supabase + Groq. Interface verde-sálvia, preparada para internacionalização.

## 1. Preparar Supabase
1. Crie um projeto Supabase.
2. Abra SQL Editor.
3. Execute `database/schema.sql`.
4. Confirme que as tabelas foram criadas e que os 20 consultores foram inseridos.
5. Configure autenticação por email em Supabase Auth.

## 2. Configurar segredos
Em Streamlit Cloud → App → Settings → Secrets, configure:

```toml
SUPABASE_URL = "https://SEU-PROJETO.supabase.co"
SUPABASE_ANON_KEY = "SUA_CHAVE_ANON"
SUPABASE_SERVICE_ROLE_KEY = "SUA_CHAVE_SERVICE_ROLE (APENAS SERVIDOR)"
GROQ_API_KEY = "SUA_CHAVE_GROQ"
GROQ_MODEL = "llama-3.3-70b-versatile"
```

Nunca coloque chaves no GitHub. A service-role key é usada apenas pelo código Python no servidor Streamlit para ler prompts privados e executar operações internas; nunca a exponha no browser nem em componentes cliente.

## 3. Executar localmente
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
streamlit run app.py
```

## 4. Publicar
Envie o repositório para GitHub e ligue-o ao Streamlit Community Cloud.

## Estado desta entrega
Esta é uma base funcional inicial, não uma versão pronta para produção. Antes de abrir ao público:
- Rever RLS e testar com duas contas distintas.
- Mover geração e agendamento de respostas para um worker fiável (Edge Function/worker externo). O agendamento atual é demonstrativo e ainda depende de atualização da página.
- Implementar validação do horário dentro da função transacional `start_consultation` antes de aceitar uma nova sessão.
- Adicionar um mecanismo seguro de heartbeat automático e limpeza agendada de sessões abandonadas.
- Implementar verificação de horário no servidor antes de iniciar consulta.
- Implementar gestão de sessões abandonadas com agendamento seguro.
- Implementar atualização em tempo real (Supabase Realtime) ou polling automático.
- Adicionar moderação de depoimentos e painel administrativo.
- Rever consentimento, privacidade, retenção e eliminação de dados.
- Completar os 20 prompts e as metodologias individualmente com testes.
- Adicionar as 20 imagens finais aprovadas em `assets/agents/`.
- Rever limites de utilização, erros, rate limits e custos da API.

## Transparência
Os consultores são personagens virtuais fictícias. As biografias e experiências são ficcionais; as respostas são geradas por IA. A interface deve manter esta informação visível e responder com transparência se alguém perguntar diretamente.


## Public repository safety
This repository intentionally excludes private consultant system prompts and credentials.
Populate the `agents` table through a private setup process after deployment. Never commit
`.streamlit/secrets.toml`, `.env`, service-role keys, Groq keys, or private prompt exports.
