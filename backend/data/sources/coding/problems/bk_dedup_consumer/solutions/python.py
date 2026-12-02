from collections import deque


def consume(window, deliveries):
    seen = set()
    order = deque()
    balances = {}
    applied = skipped = 0
    for mid, account, amount in deliveries:
        if mid in seen:
            skipped += 1
            continue
        balances[account] = balances.get(account, 0) + int(amount)
        applied += 1
        seen.add(mid)
        order.append(mid)
        if len(order) > window:
            seen.discard(order.popleft())
    out = ["%s %d" % (a, balances[a]) for a in sorted(balances, key=lambda s: s.encode())]
    out.append("applied=%d skipped=%d" % (applied, skipped))
    return out
