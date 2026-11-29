from collections import OrderedDict


def run_lru(capacity, operations):
    cache = OrderedDict()
    output = []
    for op in operations:
        if op[0] == "get":
            key = op[1]
            if key in cache:
                cache.move_to_end(key)
                output.append(cache[key])
            else:
                output.append(-1)
        else:
            _, key, value = op
            cache[key] = value
            cache.move_to_end(key)
            if len(cache) > capacity:
                cache.popitem(last=False)
            output.append(None)
    return output
