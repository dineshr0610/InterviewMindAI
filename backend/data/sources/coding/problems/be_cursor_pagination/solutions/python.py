import re

_CURSOR = re.compile(r"([0-9]{1,9}):([0-9]{1,9})")


def cursor_page(records, page_size, cursor):
    ordered = sorted(records, key=lambda r: (-r[1], -r[0]))      # newest first, then higher id first
    if cursor:
        m = _CURSOR.fullmatch(cursor)
        if not m:
            return [[], []]
        c_time, c_id = int(m.group(1)), int(m.group(2))
        ordered = [r for r in ordered if r[1] < c_time or (r[1] == c_time and r[0] < c_id)]
    page = ordered[:page_size]
    next_cursor = [page[-1][1], page[-1][0]] if len(ordered) > page_size else []
    return [[r[0] for r in page], next_cursor]
