import threading


class RequestStats:
    def __init__(self):
        self._lock = threading.Lock()
        self._data = {}

    def record(self, endpoint, latency_ms):
        with self._lock:
            s = self._data.get(endpoint)
            if s is None:
                self._data[endpoint] = [1, latency_ms, latency_ms]
            else:
                s[0] += 1
                s[1] += latency_ms
                if latency_ms > s[2]:
                    s[2] = latency_ms

    def snapshot(self):
        with self._lock:
            return {k: list(v) for k, v in self._data.items()}

    def reset(self):
        with self._lock:
            old = self._data
            self._data = {}
            return old
