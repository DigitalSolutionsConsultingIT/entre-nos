ENTRE NÓS — CORREÇÃO DO CHAT E DO FLUXO DE DEPOIMENTOS

O QUE FOI ALTERADO
1. A sala de chat mantém a caixa de escrita visível durante a preparação da resposta.
2. O heartbeat e a leitura das mensagens são tratados separadamente: uma falha de heartbeat já não esconde o chat.
3. Mensagens de resposta que ficaram presas em estado processing podem ser recuperadas após 45 segundos.
4. O temporizador continua a contar desde o início da consulta.
5. Ao terminar a consulta, aparece imediatamente a opção de publicar depoimento ou saltar.
6. Se a pessoa saltar, a decisão fica guardada e o convite não volta a aparecer nessa consulta.
7. A página A minha conta deixa de permitir criar depoimentos tardios.
8. O depoimento é publicado por uma função SQL atómica e aparece nas páginas públicas.
9. São adicionadas configurações de leitura temporal específicas para Rosalinda (Tarot), Valério (intuição simbólica) e Vesper (runas).

INSTALAÇÃO
1. Extrair o ZIP.
2. Substituir os ficheiros do repositório GitHub pelo conteúdo desta pasta, mantendo app.py na raiz.
3. No Supabase > SQL Editor, executar UMA VEZ:
   database/11_chat_persistente_feedback_no_final_previsoes.sql
4. Confirmar que os Secrets do Streamlit têm SUPABASE_URL, SUPABASE_ANON_KEY,
   GROQ_API_KEY e GROQ_MODEL. A chave privada só é necessária para operações administrativas
   de registo; o chat normal utiliza a sessão autenticada e as funções SQL.
5. Aguardar o redeploy do Streamlit.

NOTAS
- Não apaga consultas, mensagens, perfis ou depoimentos antigos.
- O temporizador é crescente e não termina automaticamente a consulta.
- A leitura temporal é simbólica e condicional, não uma promessa de acontecimentos certos.
- Foi validada a sintaxe Python e a integridade/extração do pacote. A execução contra a instância
  real Supabase/Groq ainda precisa de ser confirmada após a migração.
