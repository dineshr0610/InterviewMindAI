import pandas as pd


def impute_revenue(records):
    if not records:
        return []
    df = pd.DataFrame(records, columns=["region", "segment", "revenue"])
    rev = df["revenue"].astype("float64")
    filled = rev.fillna(rev.groupby([df["region"], df["segment"]]).transform("median"))
    filled = filled.fillna(rev.groupby(df["region"]).transform("median"))
    filled = filled.fillna(rev.median())
    return [None if pd.isna(v) else float(v) for v in filled]
