ENVS = ["dev", "staging", "prod"]


def promotion_gate(events, soak_seconds, freeze_windows):
    built = {}            # artifact -> (author, build index)
    deployed = {}         # env -> artifact
    verified = {}         # (artifact, env) -> time the env verification passed
    approvals = {}        # artifact -> set of approvers
    prod_history = set()
    out = []
    for ev in events:
        p = ev.split()
        kind, t = p[0], int(p[-1])
        if kind == "build":
            built[p[1]] = (p[2], len(built))
        elif kind == "approve":
            art, user = p[1], p[2]
            if art in built and user != built[art][0]:
                approvals.setdefault(art, set()).add(user)
        elif kind == "verify":
            art, env, status = p[1], p[2], p[3]
            if deployed.get(env) == art:
                if status == "pass":
                    verified.setdefault((art, env), t)
                else:
                    verified.pop((art, env), None)
        elif kind == "rollback":
            art = p[1]
            if art not in prod_history:
                out.append(f"REJECT rollback {art}: never ran in prod")
            else:
                deployed["prod"] = art
                out.append(f"ACCEPT rollback {art} prod")
        elif kind == "deploy":
            art, env = p[1], p[2]
            reason = None
            if art not in built:
                reason = "unknown artifact"
            elif env != "dev":
                prev = ENVS[ENVS.index(env) - 1]
                if (art, prev) not in verified:
                    reason = f"not verified in {prev}"
                elif t - verified[(art, prev)] < soak_seconds:
                    reason = f"soak time not met in {prev}"
                elif env == "prod":
                    if len(approvals.get(art, ())) < 2:
                        reason = "needs 2 approvals"
                    elif any(s <= t < e for s, e in freeze_windows):
                        reason = "change freeze"
                    elif deployed.get("prod") in built and built[deployed["prod"]][1] > built[art][1]:
                        reason = "older than current prod"
            if reason:
                out.append(f"REJECT deploy {art} {env}: {reason}")
            else:
                if deployed.get(env) != art:
                    verified.pop((art, env), None)
                deployed[env] = art
                if env == "prod":
                    prod_history.add(art)
                out.append(f"ACCEPT deploy {art} {env}")
    return out
