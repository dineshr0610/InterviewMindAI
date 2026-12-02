def tally(rows):
    stats = {}
    pts = {"win": (1, 0, 0), "draw": (0, 1, 0), "loss": (0, 0, 1)}
    flip = {"win": "loss", "loss": "win", "draw": "draw"}
    for row in rows:
        a, b, res = row.split(";")
        for team, r in ((a, res), (b, flip[res])):
            s = stats.setdefault(team, [0, 0, 0, 0])
            w, d, l = pts[r]
            s[0] += 1; s[1] += w; s[2] += d; s[3] += l
    lines = ["Team".ljust(31) + "| MP |  W |  D |  L |  P"]
    order = sorted(stats.items(), key=lambda kv: (-(3 * kv[1][1] + kv[1][2]), kv[0]))
    for team, (mp, w, d, l) in order:
        lines.append(team.ljust(31) + "| " + " | ".join("%2d" % v for v in (mp, w, d, l, 3 * w + d)))
    return lines
