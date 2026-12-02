import functools
import math

def _shares(values, lo, w, n_bins):
    counts = [0] * n_bins
    for x in values:
        b = 0 if w == 0 else min(max(math.floor((x - lo) / w), 0), n_bins - 1)
        counts[b] += 1
    return [c / len(values) if c else 0.0001 for c in counts]

def psi_drift_report(feature_names, reference, current, n_bins):
    report = []
    for name, ref, cur in zip(feature_names, reference, current):
        lo, hi = min(ref), max(ref)
        w = (hi - lo) / n_bins
        e = _shares(ref, lo, w, n_bins)
        a = _shares(cur, lo, w, n_bins)
        psi = sum((ai - ei) * math.log(ai / ei) for ai, ei in zip(a, e))
        status = "stable" if psi < 0.1 else "moderate" if psi < 0.25 else "significant"
        report.append({"feature": name, "psi": psi, "status": status})
    def order(x, y):
        if abs(x["psi"] - y["psi"]) > 1e-9:
            return -1 if x["psi"] > y["psi"] else 1
        return (x["feature"] > y["feature"]) - (x["feature"] < y["feature"])
    return sorted(report, key=functools.cmp_to_key(order))
