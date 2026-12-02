def inventory(ops):
    stock = {}
    holds = {}  # order -> {sku: [qty, expiry]}
    finished = set()
    out = []

    def live_held(sku, t):
        return sum(h[sku][0] for h in holds.values() if sku in h and h[sku][1] > t)

    for op in ops:
        kind, t = op[0], int(op[1])
        if kind == "stock":
            stock[op[2]] = stock.get(op[2], 0) + int(op[3])
            out.append("ok")
        elif kind == "available":
            out.append(str(stock.get(op[2], 0) - live_held(op[2], t)))
        elif kind == "reserve":
            order, sku, qty, ttl = op[2], op[3], int(op[4]), int(op[5])
            if order in finished:
                out.append("409")
            elif stock.get(sku, 0) - live_held(sku, t) >= qty:
                h = holds.setdefault(order, {})
                prev = h[sku][0] if sku in h and h[sku][1] > t else 0
                h[sku] = [prev + qty, t + ttl]
                out.append("reserved")
            else:
                out.append("insufficient")
        elif kind == "confirm":
            order = op[2]
            h = holds.get(order)
            if not h or order in finished:
                out.append("404")
            elif any(e <= t for _q, e in h.values()):
                del holds[order]
                finished.add(order)
                out.append("expired")
            else:
                for sku, (q, _e) in h.items():
                    stock[sku] -= q
                del holds[order]
                finished.add(order)
                out.append("confirmed")
        else:
            order = op[2]
            h = holds.get(order)
            if not h or order in finished or not any(e > t for _q, e in h.values()):
                out.append("404")
            else:
                del holds[order]
                finished.add(order)
                out.append("released")
    return out
