import contextlib

_MISSING = object()


class Spy:
    def __init__(self, target=None, *, returns=None, side_effect=None):
        self.target, self.returns, self.side_effect = target, returns, side_effect
        self.calls = []
        self._cursor = 0

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        effect = self.side_effect
        if isinstance(effect, BaseException) or (isinstance(effect, type) and issubclass(effect, BaseException)):
            raise effect
        if isinstance(effect, list):
            if self._cursor >= len(effect):
                raise AssertionError("side_effect exhausted")
            item = effect[self._cursor]
            self._cursor += 1
            if isinstance(item, BaseException):
                raise item
            return item
        if callable(effect):
            return effect(*args, **kwargs)
        if self.target is not None:
            return self.target(*args, **kwargs)
        return self.returns

    @property
    def call_count(self):
        return len(self.calls)

    def assert_called_with(self, *args, **kwargs):
        if not self.calls:
            raise AssertionError("expected a call, but the spy was never called")
        if self.calls[-1] != (args, kwargs):
            raise AssertionError(f"last call was {self.calls[-1]!r}, expected {(args, kwargs)!r}")

    def assert_called_once_with(self, *args, **kwargs):
        if len(self.calls) != 1:
            raise AssertionError(f"expected exactly one call, got {len(self.calls)}")
        self.assert_called_with(*args, **kwargs)

    def assert_any_call(self, *args, **kwargs):
        if (args, kwargs) not in self.calls:
            raise AssertionError(f"no call matched {(args, kwargs)!r}")

    def assert_not_called(self):
        if self.calls:
            raise AssertionError(f"expected no calls, got {len(self.calls)}")

    def reset(self):
        self.calls = []
        self._cursor = 0


@contextlib.contextmanager
def patch(obj, name, replacement):
    own = vars(obj) if hasattr(obj, "__dict__") else {}
    had = name in own
    original = own.get(name, _MISSING)
    setattr(obj, name, replacement)
    try:
        yield replacement
    finally:
        if had:
            setattr(obj, name, original)
        else:
            delattr(obj, name)
