def terraform_plan(config, state, schema):
    desired = {r["address"]: r for r in config}
    current = {r["address"]: r["attrs"] for r in state}
    lines = []
    add = change = destroy = 0
    for addr in sorted(set(desired) | set(current)):
        rtype = addr.split(".", 1)[0]
        info = schema.get(rtype, {})
        computed = set(info.get("computed", []))
        force_new = set(info.get("force_new", []))
        if addr not in current:
            lines.append(f"+ {addr}")
            add += 1
            continue
        if addr not in desired:
            lines.append(f"- {addr}")
            destroy += 1
            continue
        res = desired[addr]
        want = res.get("attrs", {})
        have = current[addr]
        lifecycle = res.get("lifecycle", {})
        ignored = set(lifecycle.get("ignore_changes", []))
        changed = []
        for key in set(want) | set(have):
            if key in ignored:
                continue
            if key in computed and key not in want:
                continue
            if want.get(key) != have.get(key):
                changed.append(key)
        if not changed:
            continue
        forcing = sorted(k for k in changed if k in force_new)
        if forcing:
            if lifecycle.get("prevent_destroy"):
                return [f"ERROR {addr} has lifecycle.prevent_destroy but the plan must replace it"]
            sym = "+/-" if lifecycle.get("create_before_destroy") else "-/+"
            lines.append(f"{sym} {addr} (forces replacement: {', '.join(forcing)})")
            add += 1
            destroy += 1
        else:
            lines.append(f"~ {addr} ({', '.join(sorted(changed))})")
            change += 1
    if not lines:
        return ["No changes."]
    return lines + [f"Plan: {add} to add, {change} to change, {destroy} to destroy."]
