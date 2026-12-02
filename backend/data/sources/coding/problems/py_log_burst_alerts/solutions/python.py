import re
from collections import deque
from datetime import datetime, timedelta, timezone

_LINE = re.compile(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(Z|[+-]\d{2}:\d{2}) "
                   r"(DEBUG|INFO|WARN|ERROR|CRITICAL) ([a-z0-9_-]+):(?: .*)?")


def burst_alerts(log_text, threshold, window):
    skipped = 0
    errors = {}
    for index, line in enumerate(log_text.split("\n")):
        m = _LINE.fullmatch(line)
        if not m:
            skipped += 1
            continue
        stamp, offset, level, service = m.groups()
        try:
            moment = datetime.fromisoformat(stamp + ("+00:00" if offset == "Z" else offset))
        except ValueError:
            skipped += 1
            continue
        if level in ("ERROR", "CRITICAL"):
            seconds = int(moment.astimezone(timezone.utc).timestamp())
            errors.setdefault(service, []).append((seconds, index))
    alerts = []
    for service, events in errors.items():
        events.sort()
        recent = deque()
        cooldown_until = None
        for t, _ in events:
            recent.append(t)
            while recent[0] <= t - window:
                recent.popleft()
            if len(recent) >= threshold and (cooldown_until is None or t >= cooldown_until):
                alerts.append((t, service, len(recent)))
                cooldown_until = t + window
    alerts.sort()
    out = [datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") + f" {s} {n}" for t, s, n in alerts]
    return out + [f"skipped {skipped}"]
