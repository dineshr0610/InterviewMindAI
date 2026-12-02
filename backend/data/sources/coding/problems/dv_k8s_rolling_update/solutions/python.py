def _resolve(value, replicas, round_up):
    if value.endswith("%"):
        pct = int(value[:-1])
        num = pct * replicas
        return (num + 99) // 100 if round_up else num // 100
    return int(value)


def rolling_update(replicas, max_surge, max_unavailable, new_pods_become_ready):
    if max_surge in ("0", "0%") and max_unavailable in ("0", "0%"):
        return ["ERROR maxUnavailable and maxSurge cannot both be 0"]
    surge = _resolve(max_surge, replicas, True)
    unavailable = _resolve(max_unavailable, replicas, False)
    if surge == 0 and unavailable == 0:
        unavailable = 1
    old, new, ready = replicas, 0, 0
    lines = [f"surge={surge} unavailable={unavailable}"]
    tick = 0
    while not (old == 0 and ready == replicas):
        tick += 1
        before = (old, new, ready)
        if new_pods_become_ready:
            ready = new
        can_remove = max(0, old + ready - (replicas - unavailable))
        old -= min(old, can_remove)
        room = replicas + surge - (old + new)
        new += max(0, min(room, replicas - new))
        lines.append(f"t{tick} old={old} new={new} ready={ready}")
        if (old, new, ready) == before:
            lines.append("STALLED")
            break
    return lines
