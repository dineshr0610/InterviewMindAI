from collections import deque
from itertools import islice


def chunked(iterable, size):
    if size < 1:
        raise ValueError("size must be >= 1")
    it = iter(iterable)
    while True:
        chunk = list(islice(it, size))
        if not chunk:
            return
        yield chunk


def windowed(iterable, n, step=1):
    if n < 1 or step < 1:
        raise ValueError("n and step must be >= 1")
    it = iter(iterable)
    window = deque(islice(it, n), maxlen=n)
    if len(window) < n:
        return
    yield tuple(window)
    while True:
        if step <= n:
            new = list(islice(it, step))
            window.extend(new)
            if len(new) < step:
                return
        else:
            skipped = list(islice(it, step - n))
            if len(skipped) < step - n:
                return
            window = deque(islice(it, n), maxlen=n)
            if len(window) < n:
                return
        yield tuple(window)
