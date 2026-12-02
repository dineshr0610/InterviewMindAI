import datetime


def week_over_week(rows, week_start):
    start = datetime.date.fromisoformat(week_start)
    cur_end = start + datetime.timedelta(days=6)
    prev_start = start - datetime.timedelta(days=7)
    cur, prev = {}, {}
    for date, metric, value in rows:
        d = datetime.date.fromisoformat(date)
        if start <= d <= cur_end:
            cur[metric] = cur.get(metric, 0) + int(value)
        elif prev_start <= d < start:
            prev[metric] = prev.get(metric, 0) + int(value)
    out = []
    for metric in sorted(set(cur) | set(prev)):
        c, p = cur.get(metric, 0), prev.get(metric, 0)
        if p == 0:
            change = "n/a"
        else:
            num = (c - p) * 1000
            tenths = (2 * abs(num) + p) // (2 * p)
            if tenths == 0:
                change = "0.0%"
            else:
                change = ("+" if num > 0 else "-") + "%d.%d%%" % (tenths // 10, tenths % 10)
        out.append([metric, str(c), str(p), change])
    return out
