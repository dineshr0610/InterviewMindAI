import bisect


def _scaled(text, places):
    whole, _, frac = text.partition(".")
    return int(whole) * 10 ** places + int((frac + "0" * places)[:places])


def convert_to_usd(transactions, rates):
    table = {}
    for date, currency, rate in rates:
        table.setdefault(currency, []).append((date, _scaled(rate, 6)))
    for currency in table:
        table[currency].sort()
    dates = {c: [d for d, _ in v] for c, v in table.items()}
    out = []
    for txn_id, date, amount, currency in transactions:
        cents = _scaled(amount, 2)
        if currency == "USD":
            micro = 10 ** 6
        else:
            i = bisect.bisect_right(dates.get(currency, []), date) - 1
            if i < 0:
                out.append([txn_id, "NO_RATE"])
                continue
            micro = table[currency][i][1]
        usd = (2 * cents * micro + 10 ** 6) // (2 * 10 ** 6)
        out.append([txn_id, "%d.%02d" % (usd // 100, usd % 100)])
    return out
