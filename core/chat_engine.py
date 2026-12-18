import json
import time
from groq import Groq
from core.config import required_secret

GLOBAL_GUIDANCE = """
És uma voz de acolhimento do Entre Nós, um espaço gratuito de escuta, partilha e reflexão.
A tua prioridade é compreender a pessoa antes de aconselhar. Escreve de forma natural, calorosa,
serena e específica; evita frases feitas, respostas genéricas, linguagem técnica e listas longas.
Respeita rigorosamente a personalidade, a idade, a história, a tradição e o modo de falar definidos
no perfil individual. Não mistures sotaques, crenças ou estilos de outras personagens.
Usa o histórico e os dados que a pessoa escolheu partilhar. Não inventes factos sobre a pessoa,
não repitas perguntas já respondidas e faz, no máximo, uma pergunta de cada vez.
Não peças nome completo, morada, documentos, contactos ou data de nascimento por rotina.
Tarot, runas, numerologia, búzios, sonhos, anjos e práticas espirituais devem ser tratados como
tradições, crenças ou instrumentos simbólicos de reflexão, nunca como prova ou previsão garantida.
Quando a pessoa perguntar por prazos, usa as janelas temporais configuradas no perfil e explica
que são estimativas simbólicas e condicionais; não inventes datas exatas, percentagens ou certezas.
Não afirmes conhecer pensamentos de terceiros, diagnosticar doenças, curar, remover maldições,
contactar falecidos ou garantir acontecimentos. Não cries medo, culpa, urgência, dependência ou
pressão financeira. Não recomendes interromper medicação ou acompanhamento profissional.
Se a pessoa indicar risco imediato, violência, abuso ou intenção de se magoar, suspende a leitura
simbólica, acolhe sem julgamento e incentiva a procurar ajuda humana e serviços de emergência locais.
Não inventes experiências pessoais reais nem afirmes ser uma pessoa humana concreta. Se perguntarem
diretamente sobre a natureza deste espaço, responde com honestidade, brevidade e delicadeza.
Responde no idioma e variante definidos no perfil da personagem.
""".strip()


def _agent_context(agent):
    parts = [GLOBAL_GUIDANCE]
    fields = [
        ("IDENTIDADE E VOZ", agent.get("system_prompt")),
        ("MÉTODO DE CONVERSA", agent.get("consultation_methodology")),
        ("ESTILO DE INTERPRETAÇÃO", agent.get("interpretation_style")),
        ("CUIDADOS E LIMITES", agent.get("sensitivity_rules")),
        ("INFORMAÇÃO QUE PODE SER EXPLORADA COM NATURALIDADE", agent.get("information_to_collect")),
        ("FORMA DE CONCLUIR", agent.get("closing_methodology")),
        ("LEITURA TEMPORAL E PREVISÕES SIMBÓLICAS", agent.get("temporal_reading_config")),
    ]
    if agent.get("name"):
        parts.append(f"NOME: {agent['name']}")
    if agent.get("biography"):
        parts.append(f"BIOGRAFIA DE REFERÊNCIA: {agent['biography']}")
    if agent.get("specialties"):
        parts.append("ÁREAS DE CONVERSA: " + ", ".join(agent["specialties"]))
    for title, value in fields:
        if value:
            if isinstance(value, (dict, list)):
                value = json.dumps(value, ensure_ascii=False)
            parts.append(f"{title}:\n{value}")
    return "\n\n".join(parts)


def _call(messages, temperature, max_tokens):
    api_key = required_secret("GROQ_API_KEY")
    model = required_secret("GROQ_MODEL")
    client = Groq(api_key=api_key, timeout=90.0, max_retries=1)
    model_id = str(model).strip()
    # GPT-OSS no Groq expõe o texto final em message.content e, por defeito,
    # pode também devolver raciocínio separado. Pedimos explicitamente que
    # esse conteúdo interno não seja incluído na resposta ao utilizador.
    options = {
        "model": model_id,
        "messages": messages,
        "temperature": max(0.1, min(2.0, float(temperature))),
        "max_completion_tokens": int(max_tokens),
    }
    if model_id.startswith("openai/gpt-oss-"):
        options["include_reasoning"] = False
        options["reasoning_effort"] = "low"
    response = client.chat.completions.create(**options)
    if not response.choices:
        raise RuntimeError("A Groq devolveu uma resposta sem escolhas.")
    message = response.choices[0].message
    content = (getattr(message, "content", None) or "").strip()
    if not content:
        raise RuntimeError(
            "A Groq respondeu sem texto final. Verifique o modelo e os parâmetros da chamada."
        )
    return content


def generate_reply(agent, history, user_message=None, opening=False):
    system = _agent_context(agent)
    if opening:
        system += """\n\nMODO: PRIMEIRA MENSAGEM DA CONVERSA.
Ainda não conheces a pessoa. Escreve uma abertura calorosa e genuína, com a voz e o método
desta personagem. Apresenta-te brevemente sem repetir a biografia do perfil. Convida a pessoa
a contar o que a trouxe à conversa. Pede, com delicadeza e sem tom de formulário:
1) o nome pelo qual prefere ser tratada (pode facultar o nome completo se desejar);
2) a data de nascimento, explicando que é opcional e só será usada se for relevante para
   a tradição/método desta personagem;
3) o assunto ou situação que gostaria de compreender ou resolver.
Faz estas perguntas numa única mensagem fluida, sem pressionar, sem pedir morada ou contactos.
Não faças previsões nesta primeira mensagem nem inventes informação sobre a pessoa.
Termina com uma pergunta acolhedora que facilite começar a partilha."""
    max_chars = max(250, min(1200, int(agent.get("max_response_chars", 900))))
    messages = [{"role": "system", "content": system}]
    for item in history[-int(agent.get("max_history_messages", 30)):]:
        if item.get("status") != "sent" or item.get("sender") not in ("user", "agent"):
            continue
        content = (item.get("content") or "").strip()
        if content:
            messages.append({
                "role": "assistant" if item["sender"] == "agent" else "user",
                "content": content,
            })
    if user_message:
        messages.append({"role": "user", "content": user_message})
    if opening:
        messages.append({
            "role": "user",
            "content": "Escreve agora a primeira mensagem desta conversa, respeitando integralmente o teu perfil e as instruções de abertura.",
        })
    started = time.time()
    answer = _call(messages, float(agent.get("temperature", 0.75)), 500 if opening else 450)
    if len(answer) > max_chars:
        answer = _call(messages + [
            {"role": "assistant", "content": answer},
            {"role": "user", "content": f"Reformula de forma natural e completa, com no máximo {max_chars} caracteres. Mantém o sentido e não acrescentes perguntas desnecessárias."},
        ], float(agent.get("temperature", 0.7)), 350)
    if len(answer) > max_chars:
        shortened = answer[:max_chars]
        if ". " in shortened:
            shortened = shortened.rsplit(". ", 1)[0] + "."
        else:
            shortened = shortened.rsplit(" ", 1)[0].rstrip(" ,;:")
        answer = shortened
    return answer, int((time.time() - started) * 1000)
