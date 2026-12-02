def _money(cents):
    return "{:,}.{:02d}".format(cents // 100, cents % 100)


def _pct(part, total):
    if total == 0:
        return "0.0%"
    tenths = (2000 * part + total) // (2 * total)
    return "%d.%d%%" % (tenths // 10, tenths % 10)


def _avg(cents, orders):
    return 0 if orders == 0 else (2 * cents + orders) // (2 * orders)


def sales_report(orders):
    agg = {}
    for region, cents in orders:
        a = agg.setdefault(region, [0, 0])
        a[0] += 1
        a[1] += int(cents)
    total_orders = sum(a[0] for a in agg.values())
    total = sum(a[1] for a in agg.values())
    out = [["Region", "Orders", "Revenue", "Avg Order", "Share"]]
    for region, (n, cents) in sorted(agg.items(), key=lambda kv: (-kv[1][1], kv[0])):
        out.append([region, str(n), _money(cents), _money(_avg(cents, n)), _pct(cents, total)])
    out.append(["TOTAL", str(total_orders), _money(total), _money(_avg(total, total_orders)), "100.0%" if total else "0.0%"])
    return out
