def build_plan(lines, target):
    stages = []          # dicts: name, deps(set of indexes)
    by_name = {}
    for lineno, raw in enumerate(lines, 1):
        tokens = raw.split()
        if not tokens:
            continue
        kw = tokens[0].upper()
        if kw == "FROM":
            args = [t for t in tokens[1:] if not t.startswith("--")]
            image = args[0]
            name = args[2].lower() if len(args) >= 3 and args[1].upper() == "AS" else None
            deps = set()
            if name and name in by_name:
                return [f"ERROR line {lineno}"]
            if image.lower() in by_name:
                deps.add(by_name[image.lower()])
            stages.append({"label": name if name else str(len(stages)), "deps": deps})
            if name:
                by_name[name] = len(stages) - 1
            continue
        if not stages:
            continue
        cur = len(stages) - 1
        refs = []
        for t in tokens[1:]:
            if kw == "COPY" and t.startswith("--from="):
                refs.append(t[len("--from="):])
            if kw == "RUN" and t.startswith("--mount="):
                for kv in t[len("--mount="):].split(","):
                    if kv.startswith("from="):
                        refs.append(kv[len("from="):])
        for ref in refs:
            if ref.isdigit():
                idx = int(ref)
                if idx >= cur:
                    return [f"ERROR line {lineno}"]
                stages[cur]["deps"].add(idx)
            elif ref.lower() in by_name:
                if by_name[ref.lower()] == cur:
                    return [f"ERROR line {lineno}"]
                stages[cur]["deps"].add(by_name[ref.lower()])
    if not stages:
        return ["ERROR target"]
    if target == "":
        tgt = len(stages) - 1
    elif target.lower() in by_name:
        tgt = by_name[target.lower()]
    else:
        return ["ERROR target"]
    needed = set()
    stack = [tgt]
    while stack:
        s = stack.pop()
        if s in needed:
            continue
        needed.add(s)
        stack.extend(stages[s]["deps"])
    level = {}
    for s in sorted(needed):
        level[s] = 1 + max((level[d] for d in stages[s]["deps"]), default=-1)
    out = []
    for lv in range(max(level.values()) + 1):
        out.append(",".join(stages[s]["label"] for s in sorted(needed) if level[s] == lv))
    return out
