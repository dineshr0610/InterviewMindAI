import re
from collections import defaultdict

_NUM = re.compile(r"[0-9]{1,9}")
_DIGITS = re.compile(r"[0-9]+")


def latency_report(lines):
    latencies = defaultdict(list)
    errors = defaultdict(int)
    for line in lines:
        parts = line.split(" ")
        if len(parts) != 4:
            continue
        method, target, status, latency = parts
        if not method or not target.startswith("/") or not _NUM.fullmatch(status) or not _NUM.fullmatch(latency):
            continue
        segs = ["{id}" if _DIGITS.fullmatch(s) else s for s in target.split("?", 1)[0].split("/") if s]
        key = method + " /" + "/".join(segs)
        latencies[key].append(int(latency))
        if int(status) >= 500:
            errors[key] += 1
    out = []
    for key in sorted(latencies):
        values = sorted(latencies[key])
        rank = (95 * len(values) + 99) // 100          # nearest rank = ceil(0.95 * n)
        out.append("%s count=%d p95=%d errors=%d" % (key, len(values), values[rank - 1], errors[key]))
    return out
