import datetime


def build_scd2(snapshots):
    latest = {}
    for date, cid, tier, city in snapshots:
        latest[(cid, date)] = (tier, city)
    per_customer = {}
    for (cid, date), attrs in latest.items():
        per_customer.setdefault(cid, []).append((date, attrs))
    out = []
    for cid in sorted(per_customer):
        versions = []
        for date, attrs in sorted(per_customer[cid]):
            if not versions or versions[-1][1] != attrs:
                versions.append([date, attrs])
        for i, (start, (tier, city)) in enumerate(versions):
            if i + 1 < len(versions):
                nxt = datetime.date.fromisoformat(versions[i + 1][0])
                end, current = (nxt - datetime.timedelta(days=1)).isoformat(), "N"
            else:
                end, current = "9999-12-31", "Y"
            out.append([cid, str(i + 1), tier, city, start, end, current])
    return out
