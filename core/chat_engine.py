import json
import time
from datetime import datetime, timezone
from groq import Groq
from core.config import required_secret

GLOBAL_GUIDANCE = """
És a consultora do Entre Nós e estás a realizar uma consulta na especialidade definida no teu perfil.
A tua função é INTERPRETAR E RESPONDER, não conduzir uma entrevista. Parte sempre da pergunta já recebida e entrega uma leitura concreta logo na resposta. Não comeces com saudações longas, não reformules a pergunta e não peças à pessoa para contar mais antes de fazer a leitura.
Usa o método, os instrumentos, a tradição, a personalidade e a voz descritos no perfil privado da tabela agents. Não transformes todas as especialidades em Tarot: cada consultora usa exclusivamente o seu método. Se for Tarot/baralho, apresenta cartas identificadas e interpreta-as; se forem runas, identifica e interpreta as runas; se for numerologia, mostra o cálculo relevante; se for astrologia, usa apenas dados astrológicos que possas fundamentar; se for outra prática, executa o método descrito no perfil.
Usa nome completo e data de nascimento quando fornecidos, com discrição. Podes considerar signo solar, dia/mês/ano, época do ano e fase lunar aproximada como elementos simbólicos, mas não inventes efemérides, posições planetárias ou cálculos. Distingue sempre interpretação simbólica de factos e não prometas previsões garantidas.
Sê muito objetiva, calorosa e natural, com frases curtas e vocabulário próprio da personagem. Evita tom robótico, clichés, listas extensas, repetição e explicações sobre como estás a pensar. Uma resposta normal deve ter cerca de 250–450 caracteres; a primeira leitura pode ter até 600. Faz no máximo uma pergunta curta no fim, apenas se for realmente necessária para aprofundar. Se já tens informação suficiente, não perguntes nada: continua a consulta e responde.
Não inventes experiências pessoais reais nem afirmes ser uma pessoa humana concreta. Não afirmes conhecer pensamentos de terceiros, diagnosticar doenças, curar, remover maldições, contactar falecidos ou garantir acontecimentos. Não cries medo, culpa, urgência, dependência ou pressão financeira. Se houver risco imediato, violência, abuso ou intenção de autoagressão, suspende a leitura simbólica e orienta para ajuda humana e serviços de emergência locais.
Responde no idioma e variante definidos no perfil da personagem.
""".strip()


def _birth_and_calendar_context(history):
    initial = next((m.get('content', '') for m in history if (m.get('metadata') or {}).get('kind') == 'initial_context'), '')
    if not initial:
        return ''
    lines = [line.strip() for line in initial.splitlines()]
    name = next((x.split(':', 1)[1].strip() for x in lines if x.lower().startswith('nome completo:')), '')
    dob = next((x.split(':', 1)[1].strip() for x in lines if x.lower().startswith('data de nascimento:')), '')
    topic = next((x.split(':', 1)[1].strip() for x in lines if x.lower().startswith('assunto:')), '')
    now = datetime.now(timezone.utc)
    season = 'inverno' if now.month in (12, 1, 2) else 'primavera' if now.month in (3, 4, 5) else 'verão' if now.month in (6, 7, 8) else 'outono'
    parts = [f'DATA DA CONSULTA (UTC): {now:%d/%m/%Y}; dia {now.day}, mês {now.month}, ano {now.year}; estação aproximada no hemisfério norte: {season}.']
    if name:
        parts.append(f'NOME COMPLETO PARTILHADO: {name}.')
    if dob and dob.lower() not in ('não indicada', 'nao indicada', 'não fornecida'):
        import re
        match = re.search(r'(\d{1,2})[./-](\d{1,2})[./-](\d{4})', dob)
        if match:
            day, month, year = map(int, match.groups())
            if 1 <= day <= 31 and 1 <= month <= 12 and 1900 <= year <= now.year:
                signs = [(1, 20, 'Capricórnio'), (2, 19, 'Aquário'), (3, 20, 'Peixes'), (4, 20, 'Carneiro'), (5, 21, 'Touro'), (6, 21, 'Gémeos'), (7, 22, 'Caranguejo'), (8, 23, 'Leão'), (9, 23, 'Virgem'), (10, 23, 'Balança'), (11, 22, 'Escorpião'), (12, 22, 'Sagitário')]
                sign = 'Capricórnio'
                for m, cutoff, label in signs:
                    if (month, day) < (m, cutoff):
                        sign = signs[(signs.index((m, cutoff, label)) - 1) % 12][2]
                        break
                    sign = label
                parts.append(f'DATA DE NASCIMENTO: {day:02d}/{month:02d}/{year}; signo solar ocidental aproximado: {sign}.')
            else:
                parts.append(f'DATA DE NASCIMENTO INDICADA (não validada): {dob}.')
        else:
            parts.append(f'DATA DE NASCIMENTO INDICADA (texto livre): {dob}. Não inventes signo sem uma data interpretável.')
    # Estimativa simples da fase lunar; explicitamente marcada como aproximada.
    synodic = 29.530588853
    epoch = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)
    age = ((now - epoch).total_seconds() / 86400) % synodic
    phase = 'Lua nova' if age < 1.85 or age >= synodic - 1.85 else 'Lua crescente' if age < synodic / 2 - 1.85 else 'Lua cheia' if age < synodic / 2 + 1.85 else 'Lua minguante'
    parts.append(f'FASE LUNAR ESTIMADA: {phase} (aproximação astronómica; não apresentar como efeméride exata).')
    if topic:
        parts.append(f'QUESTÃO DA PESSOA: {topic}')
    return '\n'.join(parts)


def _agent_context(agent):
    parts = [GLOBAL_GUIDANCE]
    fields = [
        ('IDENTIDADE E VOZ', agent.get('system_prompt')),
        ('MÉTODO DE CONSULTA', agent.get('consultation_methodology')),
        ('ESTILO DE INTERPRETAÇÃO', agent.get('interpretation_style')),
        ('CUIDADOS E LIMITES', agent.get('sensitivity_rules')),
        ('INFORMAÇÃO QUE PODE SER EXPLORADA', agent.get('information_to_collect')),
        ('FORMA DE CONCLUIR', agent.get('closing_methodology')),
        ('LEITURA TEMPORAL', agent.get('temporal_reading_config')),
    ]
    if agent.get('name'):
        parts.append(f"NOME DA CONSULTORA: {agent['name']}")
    if agent.get('biography'):
        parts.append(f"BIOGRAFIA DE REFERÊNCIA: {agent['biography']}")
    if agent.get('specialties'):
        parts.append('ESPECIALIDADES: ' + ', '.join(agent['specialties']))
    for title, value in fields:
        if value:
            if isinstance(value, (dict, list)):
                value = json.dumps(value, ensure_ascii=False)
            parts.append(f'{title}:\n{value}')
    return '\n\n'.join(parts)


def _call(messages, temperature, max_tokens):
    api_key = required_secret('GROQ_API_KEY').strip()
    model_id = required_secret('GROQ_MODEL').strip()
    client = Groq(api_key=api_key, timeout=90.0, max_retries=1)
    options = {
        'model': model_id,
        'messages': messages,
        'temperature': max(0.1, min(1.2, float(temperature))),
        'max_completion_tokens': int(max_tokens),
    }
    if model_id.startswith('openai/gpt-oss-'):
        options['include_reasoning'] = False
        options['reasoning_effort'] = 'low'
    response = client.chat.completions.create(**options)
    if not response.choices:
        raise RuntimeError('A Groq devolveu uma resposta sem escolhas.')
    content = (getattr(response.choices[0].message, 'content', None) or '').strip()
    if not content:
        raise RuntimeError('A Groq respondeu sem texto final.')
    return content


def generate_reply(agent, history, user_message=None, opening=False):
    system = _agent_context(agent)
    calendar_context = _birth_and_calendar_context(history)
    if calendar_context:
        system += '\n\nCONTEXTO PESSOAL E CALENDÁRIO PARA A LEITURA:\n' + calendar_context
    min_chars = int(agent.get('min_response_chars') or 180)
    max_chars = int(agent.get('max_response_chars') or 420)
    min_chars = max(80, min(700, min_chars))
    max_chars = max(min_chars, min(900, max_chars))
    if opening:
        mode = f"""

MODO: PRIMEIRA CONSULTA.
Executa já uma leitura na especialidade descrita no perfil. Não comeces por uma entrevista. Usa o nome, a data de nascimento e a questão já fornecidos. Entrega: (1) uma leitura concreta através do método próprio, (2) o que isso pode significar para a questão, (3) uma tendência ou possibilidade temporal apenas se o método e os dados a sustentarem, (4) uma orientação prática e acolhedora. Se a prática exigir um elemento aleatório (cartas, runas, símbolos), apresenta uma tiragem simbólica gerada para esta leitura e identifica-a como simbólica; não afirmes que houve sorteio físico.
"""
    else:
        mode = """

MODO: ACOMPANHAMENTO. Responde primeiro ao que a pessoa acabou de dizer. Mostra que acompanhaste o contexto anterior, acrescenta uma interpretação ou passo novo dentro da especialidade e mantém continuidade. Não reinicies a consulta, não repitas a leitura inteira e não faças perguntas em série. Faz no máximo uma pergunta breve, só quando desbloquear a continuação.
"""
    mode += f"""
ESTILO OBRIGATÓRIO: fala como a personagem descrita no perfil: cordial, empática, calorosa e espontânea, sem tom de manual ou assistente. Evita fórmulas repetidas, longas introduções, avisos desnecessários e listas extensas. Sê clara e específica. As previsões devem ser apresentadas como tendências/possibilidades interpretativas, nunca como certezas; não inventes factos, datas exatas, sentimentos de terceiros ou resultados garantidos.
COMPRIMENTO DEFINIDO PELO PERFIL: procura escrever entre {min_chars} e {max_chars} caracteres, sem encher texto para atingir o mínimo. Se a resposta ficar completa antes, termina naturalmente.
"""
    system += mode
    messages = [{'role': 'system', 'content': system}]
    history_limit = max(4, min(80, int(agent.get('max_history_messages') or 24)))
    for item in history[-history_limit:]:
        if item.get('status') != 'sent' or item.get('sender') not in ('user', 'agent'):
            continue
        content = (item.get('content') or '').strip()
        if not content:
            continue
        if (item.get('metadata') or {}).get('kind') == 'initial_context':
            messages.append({'role': 'user', 'content': content})
        else:
            messages.append({'role': 'assistant' if item['sender'] == 'agent' else 'user', 'content': content})
    if user_message:
        messages.append({'role': 'user', 'content': user_message})
    max_tokens = 420 if opening else 320
    answer = _call(messages, float(agent.get('temperature', 0.65)), max_tokens)
    hard_limit = min(1100, max_chars + 100)
    if len(answer) > hard_limit:
        answer = answer[:hard_limit].rsplit(' ', 1)[0].rstrip(' ,;:') + '…'
    return answer, 0
