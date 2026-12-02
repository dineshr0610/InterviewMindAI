def step_autoscale(capacity, min_size, max_size, cpu, cooldown):
    out = []
    last_action = None
    high_streak = low_streak = 0
    for minute, v in enumerate(cpu):
        high_streak = high_streak + 1 if v > 70 else 0
        low_streak = low_streak + 1 if 0 <= v < 30 else 0
        allowed = last_action is None or minute - last_action >= cooldown
        adj = 0
        if allowed and high_streak >= 3:
            adj = 3 if v >= 95 else 2 if v >= 85 else 1
        elif allowed and low_streak >= 5:
            adj = -1
        new = max(min_size, min(max_size, capacity + adj))
        if new != capacity:
            capacity = new
            last_action = minute
        out.append(capacity)
    return out
