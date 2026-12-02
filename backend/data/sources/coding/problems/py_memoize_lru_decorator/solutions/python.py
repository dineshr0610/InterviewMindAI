import functools
from collections import OrderedDict


def memoize(maxsize=128):
    if maxsize is not None and (not isinstance(maxsize, int) or maxsize < 1):
        raise ValueError("maxsize must be a positive integer or None")

    def decorator(fn):
        cache = OrderedDict()
        stats = {"hits": 0, "misses": 0, "bypass": 0}

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            key = (args, tuple(sorted(kwargs.items())))
            try:
                hash(key)
            except TypeError:
                stats["bypass"] += 1
                return fn(*args, **kwargs)
            if key in cache:
                stats["hits"] += 1
                cache.move_to_end(key)
                return cache[key]
            stats["misses"] += 1
            result = fn(*args, **kwargs)
            cache[key] = result
            if maxsize is not None and len(cache) > maxsize:
                cache.popitem(last=False)
            return result

        def cache_info():
            return {**stats, "size": len(cache)}

        def cache_clear():
            cache.clear()
            stats.update(hits=0, misses=0, bypass=0)

        wrapper.cache_info = cache_info
        wrapper.cache_clear = cache_clear
        return wrapper

    return decorator
