import math


def retrieval_metrics(retrieved, relevant, gains, k):
    total = [0.0, 0.0, 0.0]
    counted = 0
    for ret, rel, g in zip(retrieved, relevant, gains):
        gain = dict(zip(rel, g))
        rel_set = {r for r in rel if gain[r] > 0}
        if not rel_set:
            continue
        counted += 1
        seen, hits, rr, dcg = set(), 0, 0.0, 0.0
        for i, cid in enumerate(ret[:k], start=1):
            if cid in seen:
                continue
            seen.add(cid)
            gv = gain.get(cid, 0)
            if gv > 0:
                hits += 1
                if rr == 0.0:
                    rr = 1.0 / i
                dcg += (2 ** gv - 1) / math.log2(i + 1)
        ideal = sorted(g, reverse=True)[:k]
        idcg = sum((2 ** gv - 1) / math.log2(i + 2) for i, gv in enumerate(ideal))
        total[0] += hits / len(rel_set)
        total[1] += rr
        total[2] += dcg / idcg
    if counted == 0:
        return [0.0, 0.0, 0.0]
    return [t / counted for t in total]
