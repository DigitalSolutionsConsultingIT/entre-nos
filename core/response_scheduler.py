import random
from datetime import datetime, timedelta, timezone
def response_due_at(agent, initial=False):
    if initial:
        delay=int(agent.get("initial_message_delay_seconds",3))
    else:
        low=int(agent.get("min_response_delay_seconds",50))
        high=int(agent.get("max_response_delay_seconds",150))
        delay=random.randint(low,high)
    return datetime.now(timezone.utc)+timedelta(seconds=delay), delay
