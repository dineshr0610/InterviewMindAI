def lint_schema(tables):
    defs = {}
    order = []
    issues = []
    for spec in tables:
        name, body = spec.split("(", 1)
        body = body.rstrip(")")
        cols = []
        seen = set()
        for raw in body.split(","):
            parts = raw.split()
            col = {"name": parts[0], "type": parts[1].upper(), "pk": False, "null": False, "unique": False, "fk": None}
            i = 2
            while i < len(parts):
                w = parts[i].upper()
                if w == "PK":
                    col["pk"] = True
                elif w == "NULL":
                    col["null"] = True
                elif w == "UNIQUE":
                    col["unique"] = True
                elif w == "FK":
                    col["fk"] = parts[i + 1]
                    i += 1
                i += 1
            if col["name"] in seen:
                issues.append(f"{name}.{col['name']}: DUPLICATE_COLUMN")
                continue
            seen.add(col["name"])
            cols.append(col)
        defs[name] = cols
        order.append(name)
    for name in order:
        cols = defs[name]
        pks = [c for c in cols if c["pk"]]
        if not pks:
            issues.append(f"{name}: NO_PK")
        for c in pks:
            if c["null"]:
                issues.append(f"{name}.{c['name']}: NULLABLE_PK")
        for c in cols:
            if not c["fk"]:
                continue
            tname, _, cname = c["fk"].partition(".")
            where = f"{name}.{c['name']}"
            if tname not in defs:
                issues.append(f"{where}: FK_UNKNOWN_TABLE")
                continue
            target = next((t for t in defs[tname] if t["name"] == cname), None)
            if target is None:
                issues.append(f"{where}: FK_UNKNOWN_COLUMN")
                continue
            target_pks = [t for t in defs[tname] if t["pk"]]
            if not (target["unique"] or (target["pk"] and len(target_pks) == 1)):
                issues.append(f"{where}: FK_NOT_UNIQUE")
            if target["type"] != c["type"]:
                issues.append(f"{where}: FK_TYPE_MISMATCH")
    return sorted(issues)
