def _merge(intervals, lo, hi):
    clipped = sorted((max(s, lo), min(e, hi)) for s, e in intervals if min(e, hi) > max(s, lo))
    merged = []
    for s, e in clipped:
        if merged and s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return merged


def _overlap(a, b):
    i = j = total = 0
    while i < len(a) and j < len(b):
        lo, hi = max(a[i][0], b[j][0]), min(a[i][1], b[j][1])
        if hi > lo:
            total += hi - lo
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return total


def sla_report(period_start, period_end, incidents, maintenance, target):
    outages = _merge(incidents, period_start, period_end)
    windows = _merge(maintenance, period_start, period_end)
    eligible = (period_end - period_start) - sum(e - s for s, e in windows)
    downtime = sum(e - s for s, e in outages) - _overlap(outages, windows)
    if eligible == 0:
        return [0, 0, 100000, 1]
    up = eligible - downtime
    return [eligible, downtime, up * 100000 // eligible, 1 if up * 100000 >= target * eligible else 0]
