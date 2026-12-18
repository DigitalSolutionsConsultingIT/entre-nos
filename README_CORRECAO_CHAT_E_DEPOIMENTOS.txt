ENTRE NÓS — PACOTE DE CORREÇÃO DO CHAT

O que foi corrigido nesta versão:
1. O chat mantém a caixa de mensagem visível enquanto o consultor prepara a resposta.
2. O consultor envia a mensagem inicial após o atraso configurado na base de dados.
3. As respostas seguintes são geradas pela IA (Groq), usando o prompt privado de cada consultor e o histórico da conversa.
4. A mensagem passa pelos estados pending -> processing -> sent/failed.
5. Foi acrescentada a migração 12 para corrigir a constraint da tabela messages: os registos do Streamlit mostram que o Supabase rejeitava o estado 'processing', bloqueando a resposta inicial e as seguintes.
6. O depoimento só é solicitado depois de clicar em “Terminar conversa”; a decisão de publicar ou saltar fica registada por consulta.
7. Acrescentados __init__.py aos pacotes core e views para evitar problemas de resolução/importação do módulo views.

INSTALAÇÃO
A) Substitua os ficheiros do repositório GitHub pelos deste pacote, mantendo os Secrets já configurados.
B) No Supabase > SQL Editor, execute APENAS o ficheiro:
   database/12_fix_messages_status_chat.sql
   As migrações anteriores 01–11 devem já estar aplicadas.
C) Faça commit/push para o GitHub e aguarde o Streamlit terminar o redeploy.
D) Abra uma consulta NOVA para testar (as mensagens antigas com erro ficam no histórico).

TESTE
1. Iniciar sessão.
2. Escolher um consultor disponível e iniciar consulta.
3. Aguardar o atraso inicial configurado no perfil do consultor.
4. Confirmar que aparece a mensagem de abertura.
5. Enviar uma mensagem e aguardar o atraso definido para esse consultor.
6. Confirmar a resposta gerada pela IA e enviar outra mensagem.
7. Terminar consulta e verificar que aparece o formulário de depoimento.

NOTAS IMPORTANTES
- Não contém nem altera chaves, passwords ou Secrets.
- O pacote foi validado por compilação dos ficheiros Python e inspeção dos SQL. Não foi possível executar uma consulta real ao teu projeto Supabase/Groq a partir deste ambiente.
- Se o projeto GitHub tiver ficheiros diferentes dos incluídos aqui, substitui a pasta inteira do projeto para evitar misturar versões antigas e novas.
\n\nCORREÇÃO URGENTE DO CHAT COM IA (13)\n1. No Supabase, abrir SQL Editor.\n2. Executar o ficheiro database/13_corrigir_estado_processing_chat.sql.\n3. Fazer Reboot da aplicação Streamlit.\n4. Iniciar uma nova consulta de teste. A primeira mensagem passa a ser gerada pela IA com o prompt individual da personagem e convida a pessoa a partilhar o nome pelo qual quer ser tratada (nome completo opcional), data de nascimento (opcional) e assunto.\n\nNOTA: A migração é necessária porque o log fornecido mostra que a constraint atual rejeita o estado processing. Sem executar o SQL no Supabase, o código atualizado continuará sem conseguir concluir o ciclo da mensagem.\n