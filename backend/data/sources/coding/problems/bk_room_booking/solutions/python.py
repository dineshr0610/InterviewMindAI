import bisect


def process_bookings(buffer, ops):
    rooms = {}      # room -> (starts list, ends list, ids list) sorted by start
    info = {}       # id -> (room, start, end)
    out = []

    def find_conflict(room, s, e):
        starts, ends, ids = rooms.setdefault(room, ([], [], []))
        i = bisect.bisect_right(ends, s - buffer)
        if i < len(starts) and starts[i] < e + buffer:
            return ids[i]
        return None

    def insert(room, bid, s, e):
        starts, ends, ids = rooms[room]
        i = bisect.bisect_left(starts, s)
        starts.insert(i, s)
        ends.insert(i, e)
        ids.insert(i, bid)

    def remove(room, bid, s):
        starts, ends, ids = rooms[room]
        i = bisect.bisect_left(starts, s)
        del starts[i], ends[i], ids[i]

    for op in ops:
        p = op.split(" ")
        if p[0] == "cancel":
            if p[1] not in info:
                out.append("not found")
            else:
                room, s, _e = info.pop(p[1])
                remove(room, p[1], s)
                out.append("ok")
            continue
        if p[0] == "book":
            bid, room, s, e = p[1], p[2], int(p[3]), int(p[4])
        else:
            bid, s, e = p[1], int(p[2]), int(p[3])
            room = None
        if s >= e or s % 15 or e % 15:
            out.append("invalid")
            continue
        if p[0] == "book":
            if bid in info:
                out.append("duplicate")
                continue
            other = find_conflict(room, s, e)
            if other is None:
                insert(room, bid, s, e)
                info[bid] = (room, s, e)
                out.append("ok")
            else:
                out.append("conflict " + other)
        else:
            if bid not in info:
                out.append("not found")
                continue
            room, os_, oe = info[bid]
            remove(room, bid, os_)
            other = find_conflict(room, s, e)
            if other is None:
                insert(room, bid, s, e)
                info[bid] = (room, s, e)
                out.append("ok")
            else:
                insert(room, bid, os_, oe)
                out.append("conflict " + other)
    return out
