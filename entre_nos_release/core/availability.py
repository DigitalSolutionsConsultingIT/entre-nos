from datetime import datetime, time
from zoneinfo import ZoneInfo

def within_schedule(rows, exceptions, timezone="Europe/Lisbon", now=None):
    now = now or datetime.now(ZoneInfo(timezone))
    local = now.astimezone(ZoneInfo(timezone))
    for ex in exceptions or []:
        if ex["exception_date"] == local.date().isoformat():
            if not ex["is_available"]:
                return False
            if not ex.get("start_time") or not ex.get("end_time"):
                return True
            start, end = time.fromisoformat(ex["start_time"]), time.fromisoformat(ex["end_time"])
            t = local.time().replace(tzinfo=None)
            return (start <= t < end) if start <= end else (t >= start or t < end)
    weekday = (local.weekday() + 1) % 7
    t = local.time().replace(tzinfo=None)
    previous_weekday = (weekday + 6) % 7
    for row in rows or []:
        if not row.get("enabled", True):
            continue
        start, end = time.fromisoformat(row["start_time"]), time.fromisoformat(row["end_time"])
        if start <= end and row.get("weekday") == weekday and start <= t < end:
            return True
        if start > end and row.get("weekday") == weekday and t >= start:
            return True
        if start > end and row.get("weekday") == previous_weekday and t < end:
            return True
    return False
