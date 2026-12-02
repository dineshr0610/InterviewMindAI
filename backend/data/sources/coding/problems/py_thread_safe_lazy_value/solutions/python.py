import threading

_UNSET = object()


class LazyValue:
    def __init__(self, factory):
        self._factory = factory
        self._value = _UNSET
        self._lock = threading.Lock()

    def get(self):
        value = self._value
        if value is not _UNSET:
            return value
        with self._lock:
            if self._value is _UNSET:
                self._value = self._factory()
            return self._value

    def reset(self):
        with self._lock:
            self._value = _UNSET

    @property
    def is_set(self):
        return self._value is not _UNSET
