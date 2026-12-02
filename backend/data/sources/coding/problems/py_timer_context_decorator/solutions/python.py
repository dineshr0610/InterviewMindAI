import contextlib


class Timer(contextlib.ContextDecorator):
    _active = []

    def __init__(self, label, clock, sink):
        self.label, self.clock, self.sink = label, clock, sink
        self._starts = []
        self.elapsed = None

    def __enter__(self):
        Timer._active.append(self.label)
        self._starts.append(self.clock())
        return self

    def __exit__(self, exc_type, exc, tb):
        start = self._starts.pop()
        full = "/".join(Timer._active)
        Timer._active.pop()
        self.elapsed = self.clock() - start
        self.sink.append((full, self.elapsed, "ok" if exc_type is None else exc_type.__name__))
        return False
