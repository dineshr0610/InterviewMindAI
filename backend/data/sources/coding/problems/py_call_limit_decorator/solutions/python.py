import functools


class CallLimitExceeded(RuntimeError):
    pass


def limit_calls(max_calls):
    if max_calls < 1:
        raise ValueError("max_calls must be at least 1")

    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            if wrapper.calls >= max_calls:
                raise CallLimitExceeded(f"{fn.__name__} exceeded {max_calls} calls")
            wrapper.calls += 1
            return fn(*args, **kwargs)

        def reset():
            wrapper.calls = 0

        wrapper.calls = 0
        wrapper.reset = reset
        return wrapper

    return decorator
