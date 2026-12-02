def filtered_search(query, records, filter, k):
    def is_num(x):
        return isinstance(x, (int, float)) and not isinstance(x, bool)

    def eq(a, b):
        if isinstance(a, bool) or isinstance(b, bool):
            return isinstance(a, bool) and isinstance(b, bool) and a == b
        if is_num(a) and is_num(b):
            return a == b
        if isinstance(a, str) and isinstance(b, str):
            return a == b
        return a is None and b is None

    def cmp_ok(a, b, op):
        if not ((is_num(a) and is_num(b)) or (isinstance(a, str) and isinstance(b, str))):
            return False
        return {"$gt": a > b, "$gte": a >= b, "$lt": a < b, "$lte": a <= b}[op]

    def check(present, value, op, arg):
        if op == "$exists":
            return present == arg
        if not present:
            return op in ("$ne", "$nin")
        values = value if isinstance(value, list) else [value]
        if op == "$eq":
            return any(eq(v, arg) for v in values)
        if op == "$ne":
            return not any(eq(v, arg) for v in values)
        if op == "$in":
            return any(eq(v, a) for v in values for a in arg)
        if op == "$nin":
            return not any(eq(v, a) for v in values for a in arg)
        if isinstance(value, list):
            return False
        return cmp_ok(value, arg, op)

    def match(meta, f):
        for key, cond in f.items():
            if key == "$and":
                ok = all(match(meta, g) for g in cond)
            elif key == "$or":
                ok = any(match(meta, g) for g in cond)
            elif key == "$not":
                ok = not match(meta, cond)
            else:
                ops = cond if isinstance(cond, dict) else {"$eq": cond}
                ok = all(check(key in meta, meta.get(key), op, arg) for op, arg in ops.items())
            if not ok:
                return False
        return True

    hits = []
    for rec in records:
        if match(rec.get("metadata") or {}, filter):
            hits.append((-sum(a * b for a, b in zip(query, rec["vector"])), rec["id"]))
    hits.sort()
    return [doc_id for _, doc_id in hits[:k]]
