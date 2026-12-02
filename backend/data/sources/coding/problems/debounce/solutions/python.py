def debounce_fire_times(events, delay):
    fires = []
    for i, t in enumerate(events):
        if i == len(events) - 1 or events[i + 1] - t >= delay:
            fires.append(t + delay)
    return fires
