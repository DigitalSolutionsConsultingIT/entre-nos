import time
from groq import Groq
from core.config import secret

def generate_reply(agent, history):
    client = Groq(api_key=secret("GROQ_API_KEY"))
    messages = [{"role":"system","content":agent["system_prompt"]}]
    for item in history[-int(agent.get("max_history_messages",24)):]:
        role = "assistant" if item["sender"] == "agent" else "user"
        messages.append({"role":role,"content":item["content"]})
    started = time.time()
    response = client.chat.completions.create(
        model=secret("GROQ_MODEL","openai/gpt-oss-120b"),
        messages=messages,
        temperature=float(agent.get("temperature",0.7)),
        max_tokens=500
    )
    answer = (response.choices[0].message.content or "").strip()
    limit = int(agent.get("max_response_chars",450))
    if len(answer) > limit:
        short = client.chat.completions.create(
            model=secret("GROQ_MODEL","openai/gpt-oss-120b"),
            messages=messages+[{"role":"assistant","content":answer},{"role":"user","content":f"Reescreve a resposta completa em até {limit} caracteres. Não cortes frases a meio."}],
            temperature=0.4,
            max_tokens=300
        )
        answer = (short.choices[0].message.content or "").strip()
    if len(answer) > limit:
        answer = answer[:max(0,limit-1)].rsplit(" ",1)[0].rstrip()+"…"
    return answer, int((time.time()-started)*1000)
