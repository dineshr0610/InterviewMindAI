from bisect import bisect_left, bisect_right


def overlap_counts(sessions, queries):
    starts = sorted(s for s, _ in sessions)
    ends = sorted(e for _, e in sessions)
    return [bisect_left(starts, b) - bisect_right(ends, a) for a, b in queries]
