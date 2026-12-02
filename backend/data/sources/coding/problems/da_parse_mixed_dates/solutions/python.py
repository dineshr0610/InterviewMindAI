import pandas as pd

FORMATS = [
    (r"\d{4}-\d{2}-\d{2}", "%Y-%m-%d"),
    (r"\d{1,2}/\d{1,2}/\d{4}", "%d/%m/%Y"),
    (r"\d{8}", "%Y%m%d"),
    (r"[A-Za-z]{3} \d{1,2}, \d{4}", "%b %d, %Y"),
]


def parse_order_dates(rows):
    if not rows:
        return []
    df = pd.DataFrame(rows, columns=["record_id", "raw"])
    raw = df["raw"].str.strip()
    parsed = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    for pattern, fmt in FORMATS:
        mask = raw.str.fullmatch(pattern) & parsed.isna()
        if mask.any():
            values = raw[mask]
            if fmt.startswith("%b"):
                values = values.str.title()
            parsed.loc[mask] = pd.to_datetime(values, format=fmt, errors="coerce")
    df["iso"] = parsed.dt.strftime("%Y-%m-%d").fillna("INVALID")
    return df[["record_id", "iso"]].values.tolist()
