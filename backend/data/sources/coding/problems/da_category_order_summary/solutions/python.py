import pandas as pd


def category_summary(rows):
    if not rows:
        return []
    df = pd.DataFrame(rows, columns=["order_id", "category", "customer", "amount"])
    df["amount"] = df["amount"].astype(float)
    g = df.groupby("category").agg(
        orders=("order_id", "nunique"),
        customers=("customer", "nunique"),
        total=("amount", "sum"),
        largest=("amount", "max"),
    ).reset_index()
    g["total"] = g["total"].round(2)
    g["avg"] = (g["total"] / g["orders"]).round(2)
    g = g.sort_values(["total", "category"], ascending=[False, True])
    return [[c, int(o), int(u), float(t), float(a), float(m)]
            for c, o, u, t, a, m in zip(g["category"], g["orders"], g["customers"], g["total"], g["avg"], g["largest"])]
