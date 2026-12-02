def order_totals(products, orders):
    price_of = {}
    for sku, price, active in products:
        if active:
            price_of[sku] = price
    totals = {}
    unknown = 0
    for sku, qty in orders:
        price = price_of.get(sku)
        if price is None:
            unknown += 1
        else:
            totals[sku] = totals.get(sku, 0) + qty * price
    return {"totals": totals, "unknown": unknown}
