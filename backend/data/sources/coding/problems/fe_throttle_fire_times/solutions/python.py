def throttle_fire_times(events, interval):
    fires = []
    window_end = None
    pending = False
    for t in events:
        if pending and window_end <= t:
            fires.append(window_end)          # trailing call closes the window and opens a new one
            window_end += interval
            pending = False
        if window_end is None or t >= window_end:
            fires.append(t)                   # leading call
            window_end = t + interval
        else:
            pending = True
    if pending:
        fires.append(window_end)
    return fires
