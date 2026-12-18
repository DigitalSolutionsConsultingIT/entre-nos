import random

def delay_seconds(agent, initial=False):
    if initial:
        return max(0, min(15, int(agent.get("initial_message_delay_seconds", 3))))
    low = max(2, int(agent.get("min_response_delay_seconds", 8)))
    high = max(low, int(agent.get("max_response_delay_seconds", 18)))
    return random.randint(low, min(high, 45))
