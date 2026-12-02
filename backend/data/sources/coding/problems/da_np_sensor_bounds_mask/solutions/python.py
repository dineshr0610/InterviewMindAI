import numpy as np


def valid_readings(readings, lower, upper):
    lo = np.asarray(lower, dtype=float)
    hi = np.asarray(upper, dtype=float)
    if not readings:
        return {"valid_rows": [], "violations": [0] * len(lower)}
    x = np.asarray(readings, dtype=float)
    bad = (x < lo) | (x > hi)
    valid = np.flatnonzero(~bad.any(axis=1))
    return {"valid_rows": valid.tolist(), "violations": bad.sum(axis=0).astype(int).tolist()}
