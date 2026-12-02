import math


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _kind(v):
    if isinstance(v, dict):
        return "dict"
    if isinstance(v, (list, tuple)):
        return "sequence"
    return "other"


def _compare(actual, expected, path, rel_tol):
    if _is_number(actual) and _is_number(expected):
        if not math.isclose(actual, expected, rel_tol=rel_tol, abs_tol=0):
            raise AssertionError(f"{path}: {actual!r} != {expected!r}")
        return
    if _kind(actual) != _kind(expected) or (_kind(actual) == "other" and type(actual) is not type(expected)):
        raise AssertionError(f"{path}: expected {type(expected).__name__}, got {type(actual).__name__}")
    if isinstance(expected, dict):
        missing = sorted((k for k in expected if k not in actual), key=repr)
        if missing:
            raise AssertionError(f"{path}: missing key {missing[0]!r}")
        extra = sorted((k for k in actual if k not in expected), key=repr)
        if extra:
            raise AssertionError(f"{path}: unexpected key {extra[0]!r}")
        for key in sorted(expected, key=repr):
            _compare(actual[key], expected[key], f"{path}.{key}", rel_tol)
    elif isinstance(expected, (list, tuple)):
        if len(actual) != len(expected):
            raise AssertionError(f"{path}: length {len(actual)} != {len(expected)}")
        for i, (a, e) in enumerate(zip(actual, expected)):
            _compare(a, e, f"{path}[{i}]", rel_tol)
    elif actual != expected:
        raise AssertionError(f"{path}: {actual!r} != {expected!r}")


def assert_deep_equal(actual, expected, rel_tol=1e-9):
    _compare(actual, expected, "$", rel_tol)
