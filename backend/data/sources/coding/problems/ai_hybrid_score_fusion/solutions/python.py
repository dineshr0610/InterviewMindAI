def hybrid_fuse(lexical, semantic, alpha, k):
    def normalise(pairs):
        best = {}
        for doc_id, score in pairs:
            if doc_id not in best or score > best[doc_id]:
                best[doc_id] = score
        if not best:
            return {}
        lo, hi = min(best.values()), max(best.values())
        if hi == lo:
            return {d: 1.0 for d in best}
        return {d: (s - lo) / (hi - lo) for d, s in best.items()}

    lex, sem = normalise(lexical), normalise(semantic)
    ids = set(lex) | set(sem)
    fused = {d: alpha * sem.get(d, 0.0) + (1 - alpha) * lex.get(d, 0.0) for d in ids}
    return sorted(ids, key=lambda d: (-fused[d], d))[:k]
