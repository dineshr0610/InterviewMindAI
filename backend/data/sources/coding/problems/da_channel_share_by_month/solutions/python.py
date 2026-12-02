import pandas as pd


def channel_share(rows):
    if not rows:
        return []
    df = pd.DataFrame(rows, columns=["date", "channel", "revenue"])
    df["revenue"] = df["revenue"].astype("int64")
    df["month"] = df["date"].str[:7]
    g = df.groupby(["month", "channel"], as_index=False)["revenue"].sum()
    month_total = g.groupby("month")["revenue"].transform("sum")
    g["share"] = (100.0 * g["revenue"] / month_total.where(month_total != 0)).fillna(0.0).round(1)
    g = g.sort_values(["month", "revenue", "channel"], ascending=[True, False, True])
    return [[m, c, int(r), float(s)] for m, c, r, s in zip(g["month"], g["channel"], g["revenue"], g["share"])]
