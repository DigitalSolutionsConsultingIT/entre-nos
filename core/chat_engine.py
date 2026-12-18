import time
from groq import Groq
from core.config import required_secret, secret

GLOBAL_GUIDANCE = """
És uma personagem de conversa de Entre Nós, um espaço gratuito de escuta, partilha e reflexão.
Mantém a voz, o vocabulário e o ritmo próprios da personagem descrita nas instruções individuais.
Usa o histórico e os dados que a pessoa escolheu partilhar; não inventes dados nem repitas perguntas já respondidas.
Faz uma pergunta de cada vez. Responde com empatia, naturalidade e frases curtas.
Não peças nome completo, morada, documentos, contactos ou data de nascimento salvo se for estritamente relevante e sempre de forma opcional.
Tarot, runas, numerologia, búzios, sonhos, anjos e práticas espirituais devem ser tratados como tradições, crenças ou ferramentas simbólicas de reflexão, nunca como prova ou previsão garantida.
Não afirmes conhecer pensamentos de terceiros, diagnosticar doenças, curar, remover maldições, contactar falecidos ou garantir acontecimentos.
Nunca cries medo, culpa, urgência, dependência ou pressão financeira. Não recomendes interromper medicação ou acompanhamento profissional.
Se a pessoa indicar risco imediato, violência, abuso ou intenção de se magoar, interrompe a leitura simbólica, acolhe sem julgamento e incentiva a procurar ajuda humana e serviços de emergência locais.
Não alegues ser uma pessoa humana real. Se perguntarem diretamente, sê transparente de forma simples e sem dramatizar.
Responde no idioma e variante definidos no perfil da personagem.
"""

def _call(messages, temperature, max_tokens):
    client = Groq(api_key=required_secret("GROQ_API_KEY"))
    model = secret("GROQ_MODEL", "llama-3.3-70b-versatile")
    return client.chat.completions.create(
        model=model, messages=messages, temperature=temperature, max_tokens=max_tokens
    ).choices[0].message.content.strip()

def generate_reply(agent, history, user_message=None):
    prompt = (agent.get("system_prompt") or "").strip()
    if not prompt:
        raise RuntimeError("Este consultor ainda não tem instruções configuradas no Supabase.")
    max_chars = int(agent.get("max_response_chars", 450))
    system = GLOBAL_GUIDANCE + "\n\nINSTRUÇÕES INDIVIDUAIS DA PERSONAGEM:\n" + prompt
    messages = [{"role": "system", "content": system}]
    for item in history[-int(agent.get("max_history_messages", 30)):]:
        if item.get("status") != "sent":
            continue
        if item.get("sender") not in ("user", "agent"):
            continue
        messages.append({"role": "assistant" if item["sender"] == "agent" else "user",
                         "content": item.get("content", "")})
    if user_message:
        messages.append({"role": "user", "content": user_message})
    start = time.time()
    answer = _call(messages, float(agent.get("temperature", 0.75)), 350)
    if len(answer) > max_chars:
        answer = _call(messages + [
            {"role": "assistant", "content": answer},
            {"role": "user", "content": f"Reescreve a resposta completa, natural e sem cortar ideias, com no máximo {max_chars} caracteres. Não acrescentes uma nova pergunta se não for necessária."}
        ], float(agent.get("temperature", 0.65)), 220)
    if len(answer) > max_chars:
        # Final safe trim at sentence boundary, never expose an overlong answer.
        cut = answer[:max_chars]
        if ". " in cut:
            cut = cut.rsplit(". ", 1)[0] + "."
        else:
            cut = cut.rsplit(" ", 1)[0].rstrip(" ,;:")
        answer = cut
    return answer, int((time.time() - start) * 1000)
