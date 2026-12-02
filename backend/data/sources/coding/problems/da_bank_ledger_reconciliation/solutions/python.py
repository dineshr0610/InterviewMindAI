import datetime


def _day(s):
    return datetime.date.fromisoformat(s).toordinal()


def reconcile_bank(bank, ledger, tolerance_days):
    by_amount = {}
    for lid, date, amount in ledger:
        by_amount.setdefault(amount, []).append((_day(date), lid))
    used = set()
    matches = []
    matched_bank = set()
    for bid, date, amount in sorted(bank, key=lambda r: (r[1], r[0])):
        d = _day(date)
        best = None
        for ld, lid in by_amount.get(amount, []):
            if lid in used or abs(ld - d) > tolerance_days:
                continue
            key = (abs(ld - d), ld, lid)
            if best is None or key < best:
                best = key
        if best is not None:
            used.add(best[2])
            matched_bank.add(bid)
            matches.append(bid + "=" + best[2])
    return [matches,
            sorted(r[0] for r in bank if r[0] not in matched_bank),
            sorted(r[0] for r in ledger if r[0] not in used)]
