def replay_transactions(commands):
    committed = {}
    tx = None          # working copy while a transaction is open
    savepoints = []    # list of (name, snapshot)
    out = []
    for cmd in commands:
        p = cmd.split(" ")
        op = p[0]
        view = committed if tx is None else tx
        if op == "SET":
            view[p[1]] = p[2]
        elif op == "DELETE":
            view.pop(p[1], None)
        elif op == "GET":
            out.append(view.get(p[1], "NULL"))
        elif op == "BEGIN":
            if tx is not None:
                out.append("ERROR")
            else:
                tx, savepoints = dict(committed), []
        elif op == "COMMIT":
            if tx is None:
                out.append("ERROR")
            else:
                committed, tx, savepoints = tx, None, []
        elif op == "ROLLBACK" and len(p) == 1:
            if tx is None:
                out.append("ERROR")
            else:
                tx, savepoints = None, []
        elif op == "SAVEPOINT":
            if tx is None:
                out.append("ERROR")
            else:
                savepoints.append((p[1], dict(tx)))
        elif op in ("ROLLBACK", "RELEASE"):
            name = p[2] if op == "ROLLBACK" else p[1]
            pos = max((i for i, (n, _) in enumerate(savepoints) if n == name), default=-1) if tx is not None else -1
            if pos < 0:
                out.append("ERROR")
            elif op == "ROLLBACK":
                tx = dict(savepoints[pos][1])
                del savepoints[pos + 1:]
            else:
                del savepoints[pos:]
    final = ",".join(f"{k}={committed[k]}" for k in sorted(committed))
    out.append("FINAL " + final)
    return out
