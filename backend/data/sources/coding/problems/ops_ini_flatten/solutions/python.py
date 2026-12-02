def _strip_inline_comment(value):
    in_quotes = False
    for i, ch in enumerate(value):
        if ch == '"':
            in_quotes = not in_quotes
        elif ch in ";#" and not in_quotes and (i == 0 or value[i - 1] in " \t"):
            return value[:i]
    return value


def parse_ini(text):
    section = ""
    data = {}
    for raw in text.split("\n"):
        line = raw.strip(" \t\r")
        if not line or line[0] in ";#":
            continue
        if line[0] == "[":
            if line.endswith("]"):
                section = line[1:-1].strip(" \t")
            continue
        key, eq, value = line.partition("=")
        key = key.strip(" \t")
        if not eq or not key:
            continue
        value = _strip_inline_comment(value).strip(" \t")
        if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
            value = value[1:-1]
        data[section + "." + key if section else key] = value
    return [k + "=" + data[k] for k in sorted(data)]
