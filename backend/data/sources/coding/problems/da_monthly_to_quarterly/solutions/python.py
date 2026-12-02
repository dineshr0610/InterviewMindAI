import pandas as pd


def monthly_to_quarterly(header, rows):
    if len(header) < 2 or not rows:
        return {"columns": [header[0]], "rows": []}
    df = pd.DataFrame(rows, columns=header)
    long = df.melt(id_vars=header[0], var_name="month", value_name="value")
    long = long[long["value"].str.strip() != ""].copy()
    if long.empty:
        return {"columns": [header[0]], "rows": []}
    long["value"] = long["value"].astype(float)
    month_num = long["month"].str[5:7].astype(int)
    long["quarter"] = long["month"].str[:4] + "Q" + ((month_num - 1) // 3 + 1).astype(str)
    wide = long.groupby([header[0], "quarter"])["value"].sum().unstack(fill_value=0.0)
    wide = wide.sort_index().sort_index(axis=1)
    out_rows = [[region] + [round(float(v), 2) for v in values] for region, values in zip(wide.index, wide.values.tolist())]
    return {"columns": [header[0]] + list(wide.columns), "rows": out_rows}
