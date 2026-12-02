import math

def regression_metrics(y_true, y_pred):
    n = len(y_true)
    mean = sum(y_true) / n
    abs_err = sq_err = ss_tot = ape = 0.0
    nonzero = 0
    for t, p in zip(y_true, y_pred):
        e = p - t
        abs_err += abs(e)
        sq_err += e * e
        ss_tot += (t - mean) ** 2
        if t != 0:
            ape += 100 * abs(e) / abs(t)
            nonzero += 1
    if ss_tot == 0:
        r2 = 1.0 if sq_err == 0 else 0.0
    else:
        r2 = 1 - sq_err / ss_tot
    return [abs_err / n, math.sqrt(sq_err / n), r2, ape / nonzero if nonzero else -1.0]
