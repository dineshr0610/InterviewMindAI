import pandas as pd


def rolling_store_sales(rows):
    if not rows:
        return []
    df = pd.DataFrame(rows, columns=["store", "date", "sales"])
    df["sales"] = df["sales"].astype(float)
    df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d")
    df = df.sort_values(["store", "date"]).set_index("date")
    roll = df.groupby("store")["sales"].rolling("7D")
    means = roll.mean()
    counts = roll.count()
    out = []
    for (store, day), m, n in zip(means.index, means.values, counts.values):
        out.append([store, day.strftime("%Y-%m-%d"), round(float(m), 2), int(n)])
    return out
