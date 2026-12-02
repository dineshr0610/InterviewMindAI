from functools import cmp_to_key


def list_page(records, query):
    params = {}
    for pair in query.split("&"):
        if not pair:
            continue
        name, _, value = pair.partition("=")
        if name not in ("status", "sort", "limit", "offset") or name in params:
            return ["400 bad parameter"]
        params[name] = value
    sort = params.get("sort", "id")
    field = sort[1:] if sort.startswith("-") else sort
    if field not in ("id", "created", "title"):
        return ["400 bad sort"]
    lim, off = params.get("limit", "20"), params.get("offset", "0")
    if not (lim.isdigit() and lim.isascii() and off.isdigit() and off.isascii()) or not 1 <= int(lim) <= 100:
        return ["400 bad paging"]
    limit, offset = int(lim), int(off)
    rows = records
    if "status" in params:
        allowed = set(params["status"].split(","))
        rows = [r for r in rows if r[1] in allowed]
    desc = sort.startswith("-")

    def key(r):
        if field == "title":
            return r[3].encode()
        return int(r[0] if field == "id" else r[2])

    def cmp(a, b):
        ka, kb = key(a), key(b)
        if ka != kb:
            c = -1 if ka < kb else 1
            return -c if desc else c
        return int(a[0]) - int(b[0])

    rows = sorted(rows, key=cmp_to_key(cmp))
    page = rows[offset:offset + limit]

    def link(o):
        s = ("status=%s&" % params["status"]) if "status" in params else ""
        return s + "sort=%s&limit=%d&offset=%d" % (sort, limit, o)

    nxt = link(offset + limit) if offset + limit < len(rows) else "null"
    prv = link(max(0, offset - limit)) if offset > 0 else "null"
    return [",".join(r[0] for r in page), nxt, prv]
