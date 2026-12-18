from datetime import datetime, time
from zoneinfo import ZoneInfo
def is_within_schedule(schedule_rows, timezone="Europe/Lisbon", now=None):
    now = now or datetime.now(ZoneInfo(timezone))
    weekday = (now.weekday() + 1) % 7  # Python Monday=0; SQL Sunday=0
    current = now.time().replace(tzinfo=None)
    for row in schedule_rows:
        if row.get("weekday") != weekday or not row.get("enabled", True): continue
        start = time.fromisoformat(row["start_time"])
        end = time.fromisoformat(row["end_time"])
        if start <= end and start <= current <= end: return True
        if start > end and (current >= start or current <= end): return True
    return False
