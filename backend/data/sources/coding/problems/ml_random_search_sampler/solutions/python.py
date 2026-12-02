import math

def random_search_configs(space, n_trials, seed):
    state = seed

    def draw():
        nonlocal state
        state = (state * 1103515245 + 12345) % (2 ** 31)
        return state / 2 ** 31

    trials = []
    for _ in range(n_trials):
        cfg = {}
        for spec in space:
            u = draw()
            kind = spec["type"]
            if kind == "uniform":
                cfg[spec["name"]] = spec["low"] + u * (spec["high"] - spec["low"])
            elif kind == "loguniform":
                lo, hi = math.log(spec["low"]), math.log(spec["high"])
                cfg[spec["name"]] = math.exp(lo + u * (hi - lo))
            elif kind == "int":
                cfg[spec["name"]] = spec["low"] + math.floor(u * (spec["high"] - spec["low"] + 1))
            else:
                cfg[spec["name"]] = spec["values"][math.floor(u * len(spec["values"]))]
        trials.append(cfg)
    return trials
