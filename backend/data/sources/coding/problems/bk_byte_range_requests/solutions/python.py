import re

_SPEC = re.compile(r"^(\d*)-(\d*)$")


def range_responses(length, max_specs, headers):
    out = []
    for h in headers:
        if not h.startswith("bytes="):
            out.append("200")
            continue
        specs = [s.strip(" ") for s in h[6:].split(",")]
        parsed = []
        ok = len(specs) <= max_specs
        for s in specs:
            m = _SPEC.match(s) if ok else None
            if not m or (m.group(1) == "" and m.group(2) == ""):
                ok = False
                break
            a, b = m.group(1), m.group(2)
            if a and b and int(a) > int(b):
                ok = False
                break
            parsed.append((a, b))
        if not ok:
            out.append("200")
            continue
        ranges = []
        for a, b in parsed:
            if a == "":
                n = int(b)
                if n > 0 and length > 0:
                    ranges.append([length - min(n, length), length - 1])
            else:
                start = int(a)
                if start < length:
                    end = length - 1 if b == "" else min(int(b), length - 1)
                    ranges.append([start, end])
        if not ranges:
            out.append("416 */%d" % length)
            continue
        ranges.sort()
        merged = [ranges[0]]
        for s, e in ranges[1:]:
            if s <= merged[-1][1] + 1:
                merged[-1][1] = max(merged[-1][1], e)
            else:
                merged.append([s, e])
        if len(merged) == 1:
            out.append("206 bytes %d-%d/%d" % (merged[0][0], merged[0][1], length))
        else:
            out.append("206 multipart " + ",".join("%d-%d" % (s, e) for s, e in merged))
    return out
