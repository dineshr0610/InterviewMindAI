def pagination_items(current, total, siblings):
    if total <= 0:
        return []
    pages = {1, total}
    for p in range(current - siblings, current + siblings + 1):
        if 1 <= p <= total:
            pages.add(p)
    out = []
    prev = None
    for p in sorted(pages):
        if prev is not None:
            if p - prev == 2:
                out.append(str(prev + 1))
            elif p - prev > 2:
                out.append("...")
        out.append("[%d]" % p if p == current else str(p))
        prev = p
    return out
