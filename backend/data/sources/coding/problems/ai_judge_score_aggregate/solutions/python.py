import re

_INT = re.compile(r"-?[0-9]+")


def judge_leaderboard(judgments, min_score, max_score):
    last = {}
    for system, item, judge, text in judgments:
        last[(system, item, judge)] = text
    per_item = {}
    for (system, item, judge), text in last.items():
        t = text.strip(" ")
        if not _INT.fullmatch(t):
            continue
        v = int(t)
        if min_score <= v <= max_score:
            per_item.setdefault((system, item), []).append(v)
    per_system = {}
    for (system, item), vals in per_item.items():
        vals.sort()
        n = len(vals)
        med = vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2
        per_system.setdefault(system, []).append(med)
    rows = sorted(((sum(v) / len(v), s) for s, v in per_system.items()), key=lambda x: (-x[0], x[1]))
    out = []
    for i, (score, s) in enumerate(rows):
        rank = out[-1][0] if out and abs(out[-1][2] - score) <= 1e-9 else i + 1
        out.append([rank, s, float(score)])
    return out
