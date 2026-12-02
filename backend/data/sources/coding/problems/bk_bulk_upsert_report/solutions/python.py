import re

_SKU = re.compile(r"^[A-Z0-9-]{3,20}$")


def _num_ok(v):
    return v.isdigit() and v.isascii() and int(v) <= 10 ** 9


def batch_upsert(existing, items, mode):
    table = {r[0]: [r[0], r[1], int(r[2]), int(r[3])] for r in existing}
    seen = set()
    lines, writes = [], []
    counts = {"created": 0, "updated": 0, "unchanged": 0, "skipped": 0, "failed": 0}
    results = []
    for i, (sku, name, price, stock) in enumerate(items):
        if sku in seen and sku != "":
            results.append((i, "error:sku:duplicate", None))
            continue
        if sku != "":
            seen.add(sku)
        if sku == "":
            results.append((i, "error:sku:required", None))
            continue
        if not _SKU.match(sku):
            results.append((i, "error:sku:invalid", None))
            continue
        new = sku not in table
        err = None
        vals = {}
        for field, raw in (("name", name), ("price", price), ("stock", stock)):
            if raw == "":
                if new:
                    err = field + ":required"
                    break
                continue
            if field == "name":
                v = raw.strip(" ")
                if not 1 <= len(v) <= 40:
                    err = "name:invalid"
                    break
                vals["name"] = v
            else:
                if not _num_ok(raw):
                    err = field + ":invalid"
                    break
                vals[field] = int(raw)
        if err:
            results.append((i, "error:" + err, None))
            continue
        if new:
            results.append((i, "created", [sku, vals["name"], vals["price"], vals["stock"]]))
        else:
            cur = table[sku]
            row = [sku, vals.get("name", cur[1]), vals.get("price", cur[2]), vals.get("stock", cur[3])]
            results.append((i, "unchanged" if row == cur else "updated", row))
    failed = any(r[2] is None for r in results)
    for i, outcome, row in results:
        if row is None:
            counts["failed"] += 1
        elif mode == "atomic" and failed:
            outcome = "skipped"
            counts["skipped"] += 1
        else:
            counts[outcome] += 1
            table[row[0]] = row
        lines.append("%d:%s" % (i, outcome))
    lines.append("created={created} updated={updated} unchanged={unchanged} skipped={skipped} failed={failed}".format(**counts))
    for sku in sorted(table, key=lambda s: s.encode()):
        r = table[sku]
        lines.append("%s|%s|%d|%d" % (r[0], r[1], r[2], r[3]))
    return lines
