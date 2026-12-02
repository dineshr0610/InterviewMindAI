import pandas as pd


def winsorize_amounts(rows, lower_q, upper_q):
    if not rows:
        return []
    df = pd.DataFrame(rows, columns=["segment", "amount"])
    df["amount"] = df["amount"].astype(float)
    grouped = df.groupby("segment")["amount"]
    lo = grouped.transform(lambda s: s.quantile(lower_q))
    hi = grouped.transform(lambda s: s.quantile(upper_q))
    return df["amount"].clip(lower=lo, upper=hi).tolist()
