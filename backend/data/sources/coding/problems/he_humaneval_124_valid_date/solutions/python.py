import re

_SHAPE = re.compile(r"[0-9]{2}-[0-9]{2}-[0-9]{4}")


def valid_date(date):
    if not _SHAPE.fullmatch(date):
        return False
    month, day = int(date[0:2]), int(date[3:5])
    if month < 1 or month > 12:
        return False
    if month == 2:
        limit = 29
    elif month in (4, 6, 9, 11):
        limit = 30
    else:
        limit = 31
    return 1 <= day <= limit
