def count_patches(old, new):
    counts = {"replace": 0, "text": 0, "props": 0, "insert": 0, "remove": 0}

    def diff(a, b):
        a_text, b_text = isinstance(a, str), isinstance(b, str)
        if a_text and b_text:
            if a != b:
                counts["text"] += 1
            return
        if a_text or b_text or a["tag"] != b["tag"]:
            counts["replace"] += 1
            return
        pa, pb = a.get("props") or {}, b.get("props") or {}
        for key in set(pa) | set(pb):
            if key not in pa or key not in pb or pa[key] != pb[key]:
                counts["props"] += 1
        ca, cb = a.get("children") or [], b.get("children") or []
        for i in range(min(len(ca), len(cb))):
            diff(ca[i], cb[i])
        if len(cb) > len(ca):
            counts["insert"] += len(cb) - len(ca)
        else:
            counts["remove"] += len(ca) - len(cb)

    diff(old, new)
    return counts
