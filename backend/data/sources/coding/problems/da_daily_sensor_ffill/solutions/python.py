import pandas as pd


def daily_sensor_values(readings, end_date, max_fill):
    if not readings:
        return []
    df = pd.DataFrame(readings, columns=["sensor", "ts", "value"])
    df["ts"] = pd.to_datetime(df["ts"], format="%Y-%m-%d %H:%M")
    df["value"] = df["value"].astype(float)
    df["pos"] = range(len(df))
    df = df.sort_values(["sensor", "ts", "pos"])
    end = pd.Timestamp(end_date)
    out = []
    for sensor, g in df.groupby("sensor", sort=True):
        daily = g.set_index("ts")["value"].resample("D").last()
        days = pd.date_range(daily.index.min(), end, freq="D")
        daily = daily.reindex(days)
        if max_fill > 0:
            daily = daily.ffill(limit=max_fill)
        for day, v in zip(daily.index, daily.values):
            out.append([sensor, day.strftime("%Y-%m-%d"), None if pd.isna(v) else float(v)])
    return out
