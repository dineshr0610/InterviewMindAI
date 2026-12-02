def order_total(items, coupons):
    gross = line_discount = 0
    for _sku, category, price_text, qty_text in items:
        price, qty = int(price_text), int(qty_text)
        line = price * qty
        gross += line
        if category == "bulk" and qty >= 10:
            line_discount += line * 10 // 100
        elif category == "books":
            line_discount += (qty // 3) * price
    merchandise = gross - line_discount
    codes = set(coupons)
    coupon = 0
    if "SAVE15" in codes and merchandise >= 5000:
        coupon = max(coupon, min(merchandise * 15 // 100, 2000))
    if "WELCOME5" in codes and merchandise >= 2000:
        coupon = max(coupon, 500)
    discounted = merchandise - coupon
    shipping = 0 if not items or discounted >= 3000 or "FREESHIP" in codes else 499
    tax = (discounted * 8 + 50) // 100
    return [gross, line_discount + coupon, shipping, tax, discounted + shipping + tax]
