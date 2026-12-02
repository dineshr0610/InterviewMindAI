def tenant_decisions(documents, requests):
    docs = {d[0]: d for d in documents}
    out = []
    for user, utenant, role, action, target, htenant in requests:
        if htenant and htenant != utenant and not (role == "support" and action in ("read", "list")):
            out.append("403 tenant")
            continue
        tenant = htenant or utenant

        def visible(d):
            return d[1] == tenant and (role in ("admin", "support") or d[3] == "shared" or d[2] == user)

        if action == "list":
            ids = sorted((d[0] for d in documents if visible(d)), key=lambda s: s.encode())
            out.append("200 " + ",".join(ids))
            continue
        d = docs.get(target)
        if d is None or not visible(d):
            out.append("404")
        elif action == "read":
            out.append("200")
        elif action == "update":
            out.append("200" if role == "admin" or (role != "support" and d[2] == user) else "403")
        else:
            out.append("200" if role == "admin" else "403")
    return out
