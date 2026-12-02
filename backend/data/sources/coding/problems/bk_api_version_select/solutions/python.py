import re

_PATH = re.compile(r"^v(\d+)$")
_MEDIA = re.compile(r"^application/vnd\.shop\.v(\d+)\+json$")


def resolve_versions(versions, default_version, requests):
    status = {}
    for v in versions:
        n, s = v.split(":")
        status[int(n)] = s
    out = []
    for path, header, accept in requests:
        found = []
        segs = [s for s in path.split("/") if s]
        if segs and _PATH.match(segs[0]):
            found.append(int(segs[0][1:]))
        if header:
            if not header.isdigit() or not header.isascii():
                out.append("400 bad version")
                continue
            found.append(int(header))
        for media in accept.split(","):
            m = _MEDIA.match(media.split(";")[0].strip().lower())
            if m:
                found.append(int(m.group(1)))
                break
        if len(set(found)) > 1:
            out.append("400 conflicting versions")
            continue
        n = found[0] if found else default_version
        s = status.get(n)
        if s is None:
            out.append("404 unknown version")
        elif s == "retired":
            out.append("410 gone")
        elif s == "current":
            out.append("200 v%d" % n)
        else:
            out.append("200 v%d %s" % (n, s))
    return out
