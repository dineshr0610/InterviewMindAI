def _order(n, rails):
    period = 2 * (rails - 1)
    rail = [min(i % period, period - i % period) for i in range(n)]
    return sorted(range(n), key=lambda i: (rail[i], i))


def rail_fence(mode, text, rails):
    order = _order(len(text), rails)
    if mode == "encode":
        return "".join(text[i] for i in order)
    out = [""] * len(text)
    for k, i in enumerate(order):
        out[i] = text[k]
    return "".join(out)
