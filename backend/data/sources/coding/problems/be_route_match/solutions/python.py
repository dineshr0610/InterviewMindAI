def _segments(path):
    return [s for s in path.split("/") if s]


def match_routes(routes, requests):
    table = []
    for index, route in enumerate(routes):
        method, path = route.split(" ", 1)
        table.append((method, _segments(path), index))
    out = []
    for request in requests:
        method, target = request.split(" ", 1)
        segs = _segments(target.split("?", 1)[0])
        allowed = set()
        best = None
        for route_method, route_segs, index in table:
            if len(route_segs) != len(segs):
                continue
            params, shape, ok = [], [], True
            for pattern, value in zip(route_segs, segs):
                if len(pattern) >= 2 and pattern[0] == "{" and pattern[-1] == "}":
                    params.append(pattern[1:-1] + "=" + value)
                    shape.append(1)
                elif pattern == value:
                    shape.append(0)
                else:
                    ok = False
                    break
            if not ok:
                continue
            allowed.add(route_method)
            if route_method != method:
                continue
            if best is None or shape < best[0]:
                best = (shape, index, params)
        if not allowed:
            out.append("404")
        elif best is None:
            out.append("405 " + ",".join(sorted(allowed)))
        else:
            _, index, params = best
            out.append(str(index) + (" " + ",".join(params) if params else ""))
    return out
