import pandas as pd


def top_products(sales, n):
    if not sales or n <= 0:
        return []
    df = pd.DataFrame(sales, columns=["category", "product", "revenue"])
    df["revenue"] = df["revenue"].astype("int64")
    totals = df.groupby(["category", "product"], as_index=False)["revenue"].sum()
    totals = totals.sort_values(["category", "revenue", "product"], ascending=[True, False, True])
    totals["rank"] = totals.groupby("category").cumcount() + 1
    top = totals[totals["rank"] <= n]
    return [[c, int(r), p, int(v)] for c, r, p, v in zip(top["category"], top["rank"], top["product"], top["revenue"])]
