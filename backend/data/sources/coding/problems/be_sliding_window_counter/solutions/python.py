def sliding_window_counter(limit, window, clients, timestamps):
    state = {}                      # client -> [window index, current count, previous count]
    out = []
    for client, t in zip(clients, timestamps):
        index = t // window
        s = state.get(client)
        if s is None:
            s = state[client] = [index, 0, 0]
        elif index == s[0] + 1:
            s[0], s[1], s[2] = index, 0, s[1]
        elif index > s[0] + 1:
            s[0], s[1], s[2] = index, 0, 0
        elapsed = t - index * window
        # weighted estimate prev * (window - elapsed) / window + cur, compared without division
        allowed = s[2] * (window - elapsed) + s[1] * window < limit * window
        if allowed:
            s[1] += 1
        out.append(allowed)
    return out
