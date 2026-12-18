import random
from datetime import datetime, timedelta, timezone

def delay_seconds(agent, initial=False):
    if initial:
        return int(agent.get("initial_message_delay_seconds", 3))
    low = int(agent.get("min_response_delay_seconds", 50))
    high = min(150, int(agent.get("max_response_delay_seconds", 150)))
    return random.randint(low, max(low, high))

def due_iso(agent, initial=False):
    delay = delay_seconds(agent, initial)
    return (datetime.now(timezone.utc) + timedelta(seconds=delay)).isoformat(), delay
