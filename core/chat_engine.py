import time
from groq import Groq
from core.config import secret

def generate_reply(agent, history, user_message=None):
    api_key = secret("GROQ_API_KEY")
    if not api_key: raise RuntimeError("Configure GROQ_API_KEY nos Secrets.")
    client = Groq(api_key=api_key)
    messages = [{"role":"system","content": agent["system_prompt"]}]
    for item in history[-int(agent.get("max_history_messages",24)):]:
        role = "assistant" if item["sender"] == "agent" else "user"
        messages.append({"role": role, "content": item["content"]})
    if user_message:
        messages.append({"role":"user","content":user_message})
    start=time.time()
    result=client.chat.completions.create(
        model=secret("GROQ_MODEL","llama-3.3-70b-versatile"),
        messages=messages,
        temperature=float(agent.get("temperature",0.75)),
        max_tokens=350
    )
    text=result.choices[0].message.content.strip()
    limit=int(agent.get("max_response_chars",450))
    if len(text)>limit:
        # Ask for a shorter complete answer; never blindly truncate.
        result=client.chat.completions.create(
            model=secret("GROQ_MODEL","llama-3.3-70b-versatile"),
            messages=messages+[{"role":"assistant","content":text},
                {"role":"user","content":f"Reformula a resposta numa versão completa com no máximo {limit} caracteres. Não cortes a meio."}],
            temperature=float(agent.get("temperature",0.75)),
            max_tokens=220
        )
        text=result.choices[0].message.content.strip()
    return text, int((time.time()-start)*1000)
