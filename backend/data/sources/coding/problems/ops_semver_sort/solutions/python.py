import functools
import re

_IDENT = re.compile(r"[0-9A-Za-z-]+")
_NUMBER = re.compile(r"0|[1-9][0-9]*")


def _parse(version):
    s = version[1:] if version.startswith("v") else version
    s, plus, build = s.partition("+")
    if plus and any(not _IDENT.fullmatch(x) for x in build.split(".")):
        return None
    core, dash, pre = s.partition("-")
    nums = core.split(".")
    if len(nums) != 3 or any(not _NUMBER.fullmatch(x) for x in nums):
        return None
    pre_ids = pre.split(".") if dash else []
    for x in pre_ids:
        if not _IDENT.fullmatch(x) or (x.isdigit() and not _NUMBER.fullmatch(x)):
            return None
    return [int(x) for x in nums], pre_ids


def _cmp_ident(a, b):
    a_num, b_num = a.isdigit(), b.isdigit()
    if a_num and b_num:
        return (int(a) > int(b)) - (int(a) < int(b))
    if a_num or b_num:
        return -1 if a_num else 1          # numeric identifiers sort before alphanumeric ones
    return (a > b) - (a < b)


def _cmp(x, y):
    (core_x, pre_x), (core_y, pre_y) = x, y
    if core_x != core_y:
        return -1 if core_x < core_y else 1
    if not pre_x or not pre_y:
        return (not pre_x) - (not pre_y)   # a release outranks any pre-release
    for a, b in zip(pre_x, pre_y):
        c = _cmp_ident(a, b)
        if c:
            return c
    return (len(pre_x) > len(pre_y)) - (len(pre_x) < len(pre_y))


def sort_versions(versions):
    parsed = []
    for v in versions:
        p = _parse(v)
        if p is not None:
            parsed.append((p, v))
    parsed.sort(key=functools.cmp_to_key(lambda a, b: _cmp(a[0], b[0])))
    return [v for _, v in parsed]
