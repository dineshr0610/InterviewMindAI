from functools import cmp_to_key


def rrf_fuse(rankings, k, top_n):
    score, best = {}, {}
    for lst in rankings:
        seen = set()
        for pos, cid in enumerate(lst, start=1):
            if cid in seen:
                continue
            seen.add(cid)
            score[cid] = score.get(cid, 0.0) + 1.0 / (k + pos)
            best[cid] = min(best.get(cid, pos), pos)

    def cmp(a, b):
        if abs(score[a] - score[b]) >= 1e-9:
            return -1 if score[a] > score[b] else 1
        if best[a] != best[b]:
            return best[a] - best[b]
        return (a > b) - (a < b)

    return sorted(score, key=cmp_to_key(cmp))[:top_n]
