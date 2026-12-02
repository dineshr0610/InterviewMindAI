import re
import datetime

_INT = re.compile(r"-?[0-9]+")
_DEC = re.compile(r"-?[0-9]+(\.[0-9]+)?")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def _valid(kind, value):
    if kind == "int":
        return _INT.fullmatch(value) is not None
    if kind == "decimal":
        return _DEC.fullmatch(value) is not None
    if kind == "date":
        if not _DATE.fullmatch(value):
            return False
        try:
            datetime.date(int(value[:4]), int(value[5:7]), int(value[8:]))
            return True
        except ValueError:
            return False
    if kind == "email":
        if " " in value or value.count("@") != 1:
            return False
        local, domain = value.split("@")
        return local != "" and "." in domain and not domain.startswith(".") and not domain.endswith(".")
    if kind.startswith("enum:"):
        return value in kind[5:].split("|")
    return False


def validate_csv(schema, rows):
    header = rows[0] if rows else []
    errors = []
    seen = set()
    for col in header:
        if col in seen:
            errors.append("header: duplicate column " + col)
        seen.add(col)
    names = [s[0] for s in schema]
    for col in names:
        if col not in seen:
            errors.append("header: missing column " + col)
    for col in header:
        if col not in names and col in seen:
            errors.append("header: unexpected column " + col)
            seen.discard(col)
    if errors:
        return errors
    pos = {col: i for i, col in enumerate(header)}
    for line, row in enumerate(rows[1:], start=2):
        if len(row) != len(header):
            errors.append("line %d: expected %d fields, got %d" % (line, len(header), len(row)))
            continue
        for col, kind, required in schema:
            value = row[pos[col]]
            if value == "":
                if required == "yes":
                    errors.append("line %d: %s: required" % (line, col))
            elif not _valid(kind, value):
                errors.append("line %d: %s: invalid %s" % (line, col, "enum" if kind.startswith("enum:") else kind))
    return errors
