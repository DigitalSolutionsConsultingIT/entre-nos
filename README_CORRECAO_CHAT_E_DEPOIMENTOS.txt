ENTRE NÓS — CORREÇÃO DO CHAT E DEPOIMENTOS

ANÁLISE DO ZIP E DO LOG
O erro confirmado no log é SQLSTATE 23514: a constraint messages_status_check rejeita o estado "processing". A aplicação usa esse estado quando reclama uma resposta pendente para a IA. Por isso, a primeira mensagem e as respostas seguintes podem ficar bloqueadas antes de aparecerem no chat.

O código deste pacote já contém o fluxo de conversa: iniciar consulta, abrir diretamente a sala, criar a mensagem inicial pendente, gerar a resposta com o prompt individual do consultor e guardar as mensagens. O perfil do consultor também filtra os depoimentos por agent_id e apresenta a fotografia associada ao image_path.

PASSOS NECESSÁRIOS
1. No Supabase, abrir SQL Editor.
2. Executar UMA SÓ VEZ o ficheiro database/13_corrigir_estado_processing_chat.sql. Este ficheiro atualiza a constraint para aceitar pending, processing, sent e failed e cria o índice correspondente.
3. Não é necessário executar também database/12_fix_messages_status_chat.sql: é uma migração equivalente/duplicada, mantida no pacote por compatibilidade com a versão anterior.
4. Publicar no GitHub os ficheiros desta versão e aguardar o redeploy do Streamlit. Manter os Secrets existentes; este pacote não altera credenciais.
5. Abrir uma consulta NOVA para testar. As tentativas antigas que falharam não são automaticamente convertidas em respostas.

TESTE FUNCIONAL
1. Iniciar sessão.
2. Abrir o catálogo e escolher um consultor marcado como Disponível.
3. Abrir o perfil e confirmar fotografia, biografia, especialidades e depoimentos desse consultor.
4. Clicar em Iniciar conversa. A aplicação deve abrir a sala da consulta.
5. Aguardar o atraso inicial configurado e confirmar a mensagem de abertura.
6. Enviar uma mensagem e confirmar a resposta gerada pela IA.
7. Terminar a conversa e, se desejar, publicar um depoimento.
8. Confirmar que o depoimento aparece no perfil desse consultor e na página geral.

VALIDAÇÃO REALIZADA NESTE AMBIENTE
- Compilação de todos os ficheiros Python: concluída sem erros.
- Inspeção dos SQL e do fluxo Streamlit: concluída.
- Não foi possível executar uma consulta real ao projeto Supabase/Groq, pelo que o teste final depende da aplicação publicada e da execução da migração no teu projeto.


ATUALIZAÇÃO V4 — 18/12/2026
- A chamada ao modelo Groq usa max_completion_tokens.
- Para openai/gpt-oss-120b, define reasoning_effort=low e include_reasoning=false.
- A chamada tem timeout de 90 segundos e valida se existe texto final.
- O chat confirma o resultado da RPC antes de marcar a resposta como enviada.
- Se falhar, apresenta o detalhe técnico no próprio chat para identificar a causa.
- O prompt privado continua a ser carregado da tabela agents através da RPC get_consultation_agent_config.

Depois de publicar esta versão no GitHub/Streamlit, abre uma NOVA consulta para testar.
Se a resposta falhar, expande “Ver detalhe técnico do erro” no chat: essa informação permite
identificar se o bloqueio está na Groq, no modelo configurado ou na gravação no Supabase.
A migração SQL 13 continua a ser necessária apenas se ainda não tiver sido executada.


NOVA IMPLEMENTACAO SIMPLES DO CHAT (MIGRACAO 14)
------------------------------------------------
A versão atual do módulo de consulta usa um fluxo síncrono: grava a mensagem do utilizador,
usa o prompt privado da tabela agents para gerar a resposta pela Groq e grava a resposta.
Não usa a fila pending/processing nem os RPCs de claim/complete do chat anterior.

Antes de publicar esta versão, executar no Supabase SQL Editor o ficheiro:
database/14_chat_simples_transcript.sql

A migração cria consultations.transcript_text e a função segura
append_consultation_message. Cada mensagem é gravada em messages e a transcrição integral
é atualizada em consultations.transcript_text. A migração também preenche transcrições antigas.

Depois, publicar os ficheiros desta versão no GitHub e aguardar o redeploy do Streamlit.
A primeira abertura recolhe nome completo, data de nascimento opcional (campo de texto livre, sem calendário nem formato imposto) e assunto; estes dados são enviados como contexto ao prompt privado da consultora. Cada turno gera e grava a resposta
antes de apresentar a conversa atualizada.
