def _union(intervals):
    total, cur_s, cur_e = 0, None, None
    for s, e in sorted(intervals):
        if cur_e is None or s > cur_e:
            if cur_e is not None:
                total += cur_e - cur_s
            cur_s, cur_e = s, e
        else:
            cur_e = max(cur_e, e)
    if cur_e is not None:
        total += cur_e - cur_s
    return total


def hallucination_metrics(responses, min_chars):
    per, halluc, tot_u, tot_l, fracs = [], 0, 0, 0, []
    for r in responses:
        length = r["length"]
        unsup, alls = [], []
        for start, end, label in r["spans"]:
            s, e = max(start, 0), min(end, length)
            if s >= e or label not in ("supported", "unsupported"):
                continue
            alls.append((s, e))
            if label == "unsupported":
                unsup.append((s, e))
        u = _union(unsup)
        n = length - _union(alls)
        if length > 0:
            per.append([u / length, n / length])
            fracs.append(u / length)
        else:
            per.append([0.0, 0.0])
        if u >= min_chars:
            halluc += 1
        tot_u += u
        tot_l += length
    return {
        "per_response": per,
        "hallucinated": halluc,
        "response_rate": halluc / len(responses) if responses else 0.0,
        "micro": tot_u / tot_l if tot_l else 0.0,
        "macro": sum(fracs) / len(fracs) if fracs else 0.0,
    }
