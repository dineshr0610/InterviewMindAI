from collections import deque


def allowed_requests(timestamps, limit, window):
    recent = deque()
    result = []
    for t in timestamps:
        while recent and recent[0] <= t - window:
            recent.popleft()
        if len(recent) < limit:
            recent.append(t)
            result.append(True)
        else:
            result.append(False)
    return result
