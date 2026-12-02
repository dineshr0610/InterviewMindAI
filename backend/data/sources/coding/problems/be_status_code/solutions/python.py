def status_codes(endpoints, requests):
    by_path = {}
    for method, path, auth, body in endpoints:
        by_path.setdefault(path, {})[method] = (auth, body)
    out = []
    for method, path, credential, content_type, body, resource in requests:
        if path not in by_path:
            out.append(404)
            continue
        if method not in by_path[path]:
            out.append(405)
            continue
        auth, expects = by_path[path][method]
        if auth != "public" and credential in ("none", "expired"):
            out.append(401)
        elif auth == "admin" and credential != "admin":
            out.append(403)
        elif expects == "json" and content_type.split(";")[0].strip().lower() != "application/json":
            out.append(415)
        elif expects == "json" and body in ("empty", "malformed"):
            out.append(400)
        elif expects == "json" and body == "invalid":
            out.append(422)
        elif resource == "missing":
            out.append(404)
        else:
            out.append({"POST": 201, "DELETE": 204}.get(method, 200))
    return out
