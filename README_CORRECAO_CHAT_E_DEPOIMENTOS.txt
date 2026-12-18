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
