import functools


def make_counter(start=0, step=1):
    current = start

    def next_value():
        nonlocal current
        value = current
        current += step
        return value

    def peek():
        return current

    def reset():
        nonlocal current
        current = start

    return next_value, peek, reset


def once(fn):
    done = False
    result = None

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        nonlocal done, result
        if not done:
            result = fn(*args, **kwargs)
            done = True
        return result

    return wrapper


def pipeline(*fns):
    def run(x):
        for f in fns:
            x = f(x)
        return x
    return run


def make_multipliers(n):
    return [lambda x, i=i: x * i for i in range(n)]
