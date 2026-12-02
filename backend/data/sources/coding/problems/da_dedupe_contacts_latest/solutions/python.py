import pandas as pd


def dedupe_contacts(rows):
    df = pd.DataFrame(rows, columns=["contact_id", "email", "phone", "updated_at"])
    df["key"] = df["email"].str.strip().str.lower()
    df = df[df["key"] != ""].copy()
    if df.empty:
        return []
    df["ts"] = pd.to_datetime(df["updated_at"], format="%Y-%m-%d %H:%M:%S")
    df["pos"] = range(len(df))
    latest = df.sort_values(["key", "ts", "pos"]).drop_duplicates("key", keep="last")
    return latest[["key", "contact_id", "phone", "updated_at"]].values.tolist()
