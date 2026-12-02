import itertools


class _Sub:
    __slots__ = ("seq", "priority", "handler", "once", "active")

    def __init__(self, seq, priority, handler, once):
        self.seq, self.priority, self.handler, self.once, self.active = seq, priority, handler, once, True


class EventBus:
    def __init__(self):
        self.errors = []
        self._subs = {}
        self._seq = itertools.count()

    def subscribe(self, event, handler, priority=0, once=False):
        sub = _Sub(next(self._seq), priority, handler, once)
        self._subs.setdefault(event, []).append(sub)

        def unsubscribe():
            if sub.active:
                sub.active = False
                self._subs[event].remove(sub)

        return unsubscribe

    def publish(self, event, payload):
        matching = list(self._subs.get(event, []))
        if event != "*":
            matching += self._subs.get("*", [])
        matching.sort(key=lambda s: (-s.priority, s.seq))
        called = 0
        for sub in matching:
            if not sub.active:
                continue
            if sub.once:
                sub.active = False
                for subs in self._subs.values():
                    if sub in subs:
                        subs.remove(sub)
            called += 1
            try:
                sub.handler(event, payload)
            except Exception as exc:
                self.errors.append((event, type(exc).__name__))
        return called
