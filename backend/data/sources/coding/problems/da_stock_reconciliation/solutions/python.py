import pandas as pd


def reconcile_stock(system_rows, counted_rows):
    cols = ["warehouse", "sku", "qty"]
    sys_df = pd.DataFrame(system_rows, columns=cols).astype({"qty": "int64"})
    cnt_df = pd.DataFrame(counted_rows, columns=cols).astype({"qty": "int64"})
    sys_df = sys_df.groupby(["warehouse", "sku"], as_index=False)["qty"].sum()
    cnt_df = cnt_df.groupby(["warehouse", "sku"], as_index=False)["qty"].sum()
    merged = sys_df.merge(cnt_df, on=["warehouse", "sku"], how="outer",
                          suffixes=("_sys", "_cnt"), indicator=True)
    merged[["qty_sys", "qty_cnt"]] = merged[["qty_sys", "qty_cnt"]].fillna(0)
    merged["diff"] = (merged["qty_cnt"] - merged["qty_sys"]).astype("int64")
    status = {"left_only": "missing_in_count", "right_only": "unexpected_in_count", "both": "qty_mismatch"}
    merged["status"] = merged["_merge"].astype(str).map(status)
    out = merged[(merged["_merge"] != "both") | (merged["diff"] != 0)]
    out = out.sort_values(["warehouse", "sku"])
    return [[w, s, st, int(d)] for w, s, st, d in zip(out["warehouse"], out["sku"], out["status"], out["diff"])]
