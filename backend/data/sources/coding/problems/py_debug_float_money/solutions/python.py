from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")


def split_bill(total, people, tip_percent):
    if people < 1:
        raise ValueError("people must be >= 1")
    amount = Decimal(total)
    tip = (amount * Decimal(tip_percent) / 100).quantize(CENT, rounding=ROUND_HALF_UP)
    grand_total = amount + tip
    cents = int(grand_total * 100)
    base, extra = divmod(cents, people)
    shares = [Decimal(base + (1 if i < extra else 0)) / 100 for i in range(people)]
    return {
        "tip": str(tip),
        "grand_total": str(grand_total.quantize(CENT)),
        "shares": [str(s.quantize(CENT)) for s in shares],
    }
