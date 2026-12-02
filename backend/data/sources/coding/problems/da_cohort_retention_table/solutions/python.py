import pandas as pd


def _month_index(dates):
    return dates.dt.year * 12 + dates.dt.month - 1


def cohort_retention(signups, events, as_of_month, max_offset):
    if not signups:
        return []
    users = pd.DataFrame(signups, columns=["user", "signup"])
    users["signup"] = pd.to_datetime(users["signup"], format="%Y-%m-%d")
    users["cohort_idx"] = _month_index(users["signup"])
    users["cohort"] = users["signup"].dt.strftime("%Y-%m")
    sizes = users.groupby("cohort")["user"].nunique()
    ev = pd.DataFrame(events, columns=["user", "day"])
    ev["day"] = pd.to_datetime(ev["day"], format="%Y-%m-%d")
    ev = ev.merge(users, on="user", how="inner")
    ev = ev[ev["day"] >= ev["signup"]].copy()
    ev["offset"] = _month_index(ev["day"]) - ev["cohort_idx"]
    active = ev.groupby(["cohort", "offset"])["user"].nunique()
    as_of = int(as_of_month[:4]) * 12 + int(as_of_month[5:7]) - 1
    out = []
    for cohort, size in sizes.sort_index().items():
        c_idx = int(cohort[:4]) * 12 + int(cohort[5:7]) - 1
        row = [cohort, int(size)]
        for k in range(max_offset + 1):
            if c_idx + k > as_of:
                row.append(None)
            else:
                n = int(active.get((cohort, k), 0))
                row.append(round(100.0 * n / int(size), 1))
        out.append(row)
    return out
