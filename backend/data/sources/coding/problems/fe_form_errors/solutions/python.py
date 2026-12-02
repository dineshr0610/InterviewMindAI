import re


def _is_email(value):
    if re.search(r"\s", value) or value.count("@") != 1:
        return False
    local, domain = value.split("@")
    return bool(local) and "." in domain and not domain.startswith(".") and not domain.endswith(".") \
        and ".." not in domain


def validate_form(values, rules):
    errors = {}
    for field, field_rules in rules.items():
        value = values.get(field, "").strip()
        if value == "":
            if "required" in field_rules:
                errors[field] = "required"
            continue
        for rule in field_rules:
            name, _, arg = rule.partition(":")
            if name == "min":
                ok = len(value) >= int(arg)
            elif name == "max":
                ok = len(value) <= int(arg)
            elif name == "email":
                ok = _is_email(value)
            elif name == "numeric":
                ok = re.fullmatch(r"-?[0-9]+", value) is not None
            elif name == "match":
                ok = value == values.get(arg, "").strip()
            else:
                ok = True
            if not ok:
                errors[field] = name
                break
    return errors
