def _tolerates(tolerations, taint):
    for t in tolerations:
        if t.get("effect") and t["effect"] != taint["effect"]:
            continue
        op = t.get("operator", "Equal")
        if op == "Exists":
            if not t.get("key") or t["key"] == taint["key"]:
                return True
        elif t.get("key") == taint["key"] and t.get("value", "") == taint.get("value", ""):
            return True
    return False


def schedule_pods(nodes, pods):
    free = {n["name"]: [n["cpu"], n["memory"]] for n in nodes}
    result = []
    for pod in pods:
        tol = pod.get("tolerations") or []
        selector = pod.get("nodeSelector") or {}
        best = None
        for n in nodes:
            labels = n.get("labels") or {}
            if any(labels.get(k) != v for k, v in selector.items()):
                continue
            taints = n.get("taints") or []
            if any(t["effect"] in ("NoSchedule", "NoExecute") and not _tolerates(tol, t) for t in taints):
                continue
            cpu_left = free[n["name"]][0] - pod["cpu"]
            mem_left = free[n["name"]][1] - pod["memory"]
            if cpu_left < 0 or mem_left < 0:
                continue
            soft = sum(1 for t in taints if t["effect"] == "PreferNoSchedule" and not _tolerates(tol, t))
            score = (cpu_left * 100 // n["cpu"] + mem_left * 100 // n["memory"]) // 2
            key = (soft, -score, n["name"])
            if best is None or key < best[0]:
                best = (key, n["name"])
        if best is None:
            result.append(f"{pod['name']} Pending")
        else:
            name = best[1]
            free[name][0] -= pod["cpu"]
            free[name][1] -= pod["memory"]
            result.append(f"{pod['name']} -> {name}")
    return result
