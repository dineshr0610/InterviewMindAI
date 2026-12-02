def _winner(ca, na, cb, nb):
    left, right = ca * nb, cb * na
    if left > right:
        return "A"
    if right > left:
        return "B"
    return "tie"


def simpsons_check(rows):
    seg = {}
    tot = {"A": [0, 0], "B": [0, 0]}
    for segment, variant, conv, users in rows:
        s = seg.setdefault(segment, {"A": [0, 0], "B": [0, 0]})
        s[variant][0] += int(conv)
        s[variant][1] += int(users)
        tot[variant][0] += int(conv)
        tot[variant][1] += int(users)
    overall = _winner(tot["A"][0], tot["A"][1], tot["B"][0], tot["B"][1])
    winners = [_winner(s["A"][0], s["A"][1], s["B"][0], s["B"][1])
               for s in seg.values() if s["A"][1] > 0 and s["B"][1] > 0]
    if not winners:
        verdict = "insufficient"
    elif all(w == overall for w in winners):
        verdict = "consistent"
    elif overall != "tie" and all(w == ("B" if overall == "A" else "A") for w in winners):
        verdict = "paradox"
    else:
        verdict = "mixed"
    return [overall, verdict]
