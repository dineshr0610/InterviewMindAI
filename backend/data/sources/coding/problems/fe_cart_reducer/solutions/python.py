COUPONS = {"SAVE10": ("percent", 10), "HALF": ("percent", 50), "FLAT500": ("flat", 500)}


def cart_reducer(actions):
    items = []
    coupon = None
    for action in actions:
        kind = action.get("type")
        if kind == "add":
            existing = next((it for it in items if it["id"] == action["id"]), None)
            if existing:
                existing["qty"] += action["qty"]
                existing["price"] = action["price"]
            else:
                items.append({"id": action["id"], "price": action["price"], "qty": action["qty"]})
        elif kind == "remove":
            items = [it for it in items if it["id"] != action["id"]]
        elif kind == "set_qty":
            existing = next((it for it in items if it["id"] == action["id"]), None)
            if existing and action["qty"] <= 0:
                items = [it for it in items if it["id"] != action["id"]]
            elif existing:
                existing["qty"] = action["qty"]
        elif kind == "apply_coupon":
            if action.get("code") in COUPONS:
                coupon = action["code"]
        elif kind == "remove_coupon":
            coupon = None
        elif kind == "clear":
            items, coupon = [], None
    subtotal = sum(it["price"] * it["qty"] for it in items)
    discount = 0
    if coupon:
        mode, amount = COUPONS[coupon]
        discount = subtotal * amount // 100 if mode == "percent" else min(amount, subtotal)
    return {"items": items, "coupon": coupon, "subtotal": subtotal, "discount": discount,
            "total": subtotal - discount}
