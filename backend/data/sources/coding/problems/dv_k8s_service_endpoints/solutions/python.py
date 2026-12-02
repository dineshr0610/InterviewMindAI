def _ip_key(ip):
    a, b, c, d = (int(x) for x in ip.split("."))
    return (a, b, c, d)


def service_endpoints(service, pods):
    selector = service.get("selector") or {}
    if not selector:
        return []
    publish = bool(service.get("publishNotReadyAddresses"))
    chosen = []
    for pod in pods:
        labels = pod.get("labels") or {}
        if any(labels.get(k) != v for k, v in selector.items()):
            continue
        if not pod.get("ip") or pod.get("phase") in ("Succeeded", "Failed"):
            continue
        if not publish and (not pod.get("ready") or pod.get("terminating")):
            continue
        chosen.append(pod)
    out = []
    for sp in service.get("ports") or []:
        target = sp.get("targetPort", sp["port"])
        addrs = set()
        for pod in chosen:
            if isinstance(target, int):
                addrs.add((pod["ip"], target))
            else:
                for cp in pod.get("containerPorts") or []:
                    if cp.get("name") == target:
                        addrs.add((pod["ip"], cp["containerPort"]))
                        break
        ordered = sorted(addrs, key=lambda a: (_ip_key(a[0]), a[1]))
        name = sp.get("name") or str(sp["port"])
        out.append(name + " " + (",".join(f"{ip}:{port}" for ip, port in ordered) or "-"))
    return out
