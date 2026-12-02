def _active(start, end, month):
    return start <= month and (end == "" or month <= end)


def _prev_month(month):
    y, m = int(month[:4]), int(month[5:7])
    y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    return "%04d-%02d" % (y, m)


def subscription_kpis(subscriptions, month):
    prev = _prev_month(month)
    active_prev, active_now = set(), set()
    mrr_cents = 0
    for user, start, end, fee in subscriptions:
        if _active(start, end, prev):
            active_prev.add(user)
        if _active(start, end, month):
            active_now.add(user)
            mrr_cents += int(fee)
    churned = len(active_prev - active_now)
    churn_rate = churned / len(active_prev) if active_prev else 0.0
    mrr = mrr_cents / 100
    arpu = mrr / len(active_now) if active_now else 0.0
    return [float(len(active_prev)), float(churned), churn_rate, mrr, arpu]
