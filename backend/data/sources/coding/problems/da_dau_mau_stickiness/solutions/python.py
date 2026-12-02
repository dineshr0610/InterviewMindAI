import calendar


def dau_mau_stickiness(events, month):
    year, mon = int(month[:4]), int(month[5:7])
    days = calendar.monthrange(year, mon)[1]
    daily = {}
    monthly = set()
    for user, date in events:
        if date[:7] != month:
            continue
        daily.setdefault(date, set()).add(user)
        monthly.add(user)
    avg_dau = sum(len(u) for u in daily.values()) / days
    mau = len(monthly)
    return [avg_dau, float(mau), avg_dau / mau if mau else 0.0]
