def _pct(covered, total):
    if total == 0:
        return "100.00"
    bp = covered * 10000 // total
    return "%d.%02d" % (bp // 100, bp % 100)


def coverage_report(executable, executed, branches):
    lines = sorted(set(executable))
    ran = set(executed)
    covered = sum(1 for ln in lines if ln in ran)
    taken = sum(1 for b in branches if b[2] > 0)
    ranges, run = [], []
    for ln in lines + [None]:
        if ln is not None and ln not in ran:
            run.append(ln)
            continue
        if run:
            ranges.append(str(run[0]) if len(run) == 1 else "%d-%d" % (run[0], run[-1]))
            run = []
    per_line = {}
    for line, _branch, count in branches:
        t, n = per_line.get(line, (0, 0))
        per_line[line] = (t + (1 if count > 0 else 0), n + 1)
    partial = [str(ln) for ln in sorted(per_line) if 0 < per_line[ln][0] < per_line[ln][1]]
    return [
        "lines %d/%d %s%%" % (covered, len(lines), _pct(covered, len(lines))),
        "branches %d/%d %s%%" % (taken, len(branches), _pct(taken, len(branches))),
        "missed " + (",".join(ranges) or "-"),
        "partial " + (",".join(partial) or "-"),
    ]
