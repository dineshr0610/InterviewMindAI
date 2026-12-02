import datetime
import re
from decimal import Decimal

_AMOUNT = re.compile(r"[0-9]+(\.[0-9]{1,2})?")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def _split(line):
    fields, field, i, quoted_field = [], "", 0, False
    in_quotes = False
    while i < len(line):
        ch = line[i]
        if in_quotes:
            if ch == '"':
                if i + 1 < len(line) and line[i + 1] == '"':
                    field += '"'
                    i += 1
                else:
                    in_quotes = False
            else:
                field += ch
        elif ch == '"' and field.strip() == "":
            in_quotes, quoted_field, field = True, True, ""
        elif ch == ",":
            fields.append(field if quoted_field else field.strip())
            field, quoted_field = "", False
        else:
            field += ch
        i += 1
    fields.append(field if quoted_field else field.strip())
    return fields


def sales_report(csv_text):
    lines = [(n, raw.rstrip("\r")) for n, raw in enumerate(csv_text.split("\n"), 1)]
    lines = [(n, l) for n, l in lines if l.strip()]
    if not lines:
        return ["error: missing column date"]
    header = [h.strip().lower() for h in _split(lines[0][1])]
    col = {}
    for name in ("date", "region", "amount", "qty"):
        if name not in header:
            return [f"error: missing column {name}"]
        col[name] = header.index(name)
    regions, errors = {}, []
    for n, line in lines[1:]:
        f = _split(line)
        if len(f) != len(header):
            errors.append(f"line {n}: field count")
            continue
        amount, qty, date, region = f[col["amount"]], f[col["qty"]], f[col["date"]], f[col["region"]]
        if not _AMOUNT.fullmatch(amount):
            errors.append(f"line {n}: bad amount")
            continue
        if not qty.isdigit() or not qty.isascii() or int(qty) == 0:
            errors.append(f"line {n}: bad qty")
            continue
        try:
            if not _DATE.fullmatch(date):
                raise ValueError(date)
            day = datetime.date.fromisoformat(date)
        except ValueError:
            errors.append(f"line {n}: bad date")
            continue
        if not region:
            errors.append(f"line {n}: empty region")
            continue
        total, count, last = regions.get(region, (Decimal(0), 0, day))
        regions[region] = (total + Decimal(amount) * int(qty), count + 1, max(last, day))
    ordered = sorted(regions.items(), key=lambda kv: (-kv[1][0], kv[0]))
    report = [f"{r}: revenue {t:.2f}, orders {c}, last {d.isoformat()}" for r, (t, c, d) in ordered]
    return report + errors
