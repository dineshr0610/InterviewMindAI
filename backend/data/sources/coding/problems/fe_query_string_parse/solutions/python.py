HEX = "0123456789abcdefABCDEF"


def _decode(text):
    text = text.replace("+", " ")
    out = bytearray()
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "%" and i + 2 < len(text) and text[i + 1] in HEX and text[i + 2] in HEX:
            out.append(int(text[i + 1:i + 3], 16))
            i += 3
        else:
            out.extend(ch.encode("utf-8"))
            i += 1
    return out.decode("utf-8")


def parse_query(query):
    if query.startswith("?"):
        query = query[1:]
    values = {}
    forced = set()
    for segment in query.split("&"):
        if not segment:
            continue
        key, _, value = segment.partition("=")
        key, value = _decode(key), _decode(value)
        if key.endswith("[]"):
            key = key[:-2]
            forced.add(key)
        if not key:
            continue
        values.setdefault(key, []).append(value)
    return {k: (v if len(v) > 1 or k in forced else v[0]) for k, v in values.items()}
