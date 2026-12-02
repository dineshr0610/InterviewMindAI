def reconcile(client, desired, owner):
    actual = {r["name"]: r for r in client.list()}
    result = {"created": [], "updated": [], "deleted": [], "conflicts": [], "failed": []}

    def attempt(bucket, name, call, *args):
        try:
            call(*args)
        except Exception:
            result["failed"].append(name)
        else:
            result[bucket].append(name)

    def owned(resource):
        return (resource.get("tags") or {}).get("managed-by") == owner

    for name in sorted(desired):
        if name not in actual:
            attempt("created", name, client.create, name, dict(desired[name]), {"managed-by": owner})
    for name in sorted(desired):
        if name not in actual:
            continue
        current = actual[name]["spec"]
        drift = any(key not in current or current[key] != value for key, value in desired[name].items())
        if not drift:
            continue
        if not owned(actual[name]):
            result["conflicts"].append(name)
            continue
        attempt("updated", name, client.update, name, dict(desired[name]))
    for name in sorted(actual):
        if name not in desired and owned(actual[name]):
            attempt("deleted", name, client.delete, name)
    return result
