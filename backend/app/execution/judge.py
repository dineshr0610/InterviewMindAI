"""Server-side comparison of candidate output with expected output.

The judge runs in the API process. Expected outputs never leave it: they are not written to the sandbox's
working directory, not passed on the sandbox's stdin, and not returned to clients for hidden tests.

Comparison modes (``problem.comparison.mode``):

* ``exact``            deep equality; floats anywhere in the value use the tolerance
* ``unordered``        top-level list compared as a multiset (order ignored)
* ``unordered_nested`` like ``unordered`` and every inner list is also order-insensitive
                       (e.g. "return all groups of anagrams")
* ``float``            numeric (or list of numerics) with ``abs_tol`` / ``rel_tol``
* ``sql_rows``         SQL result sets (``{"columns": [...], "rows": [[...]]}``), ordered when
                       ``order_matters`` is true, otherwise compared as multisets of rows
"""

from __future__ import annotations

import json
import math
from typing import Any, Dict

DEFAULT_ABS_TOL = 1e-6
DEFAULT_REL_TOL = 1e-9
COMPARISON_MODES = ("exact", "unordered", "unordered_nested", "float", "sql_rows", "text")


def _canon(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def deep_equal(actual: Any, expected: Any, abs_tol: float = DEFAULT_ABS_TOL, rel_tol: float = DEFAULT_REL_TOL) -> bool:
    if isinstance(expected, bool) or isinstance(actual, bool):
        return type(actual) is type(expected) and actual == expected
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        if isinstance(expected, float) or isinstance(actual, float):
            return math.isclose(float(actual), float(expected), rel_tol=rel_tol, abs_tol=abs_tol)
        return actual == expected
    if isinstance(expected, list) and isinstance(actual, list):
        return len(actual) == len(expected) and all(deep_equal(a, e, abs_tol, rel_tol) for a, e in zip(actual, expected))
    if isinstance(expected, dict) and isinstance(actual, dict):
        return actual.keys() == expected.keys() and all(deep_equal(actual[k], expected[k], abs_tol, rel_tol) for k in expected)
    return actual == expected


def _sorted_multiset(values: list) -> list:
    return sorted(values, key=_canon)


def _round_floats(value: Any, digits: int = 6) -> Any:
    if isinstance(value, float):
        return round(value, digits)
    if isinstance(value, list):
        return [_round_floats(v, digits) for v in value]
    return value


def _sql_equal(actual: Any, expected: Any, comparison: Dict[str, Any]) -> bool:
    if not isinstance(actual, dict) or not isinstance(expected, dict):
        return False
    a_rows, e_rows = actual.get("rows") or [], expected.get("rows") or []
    a_cols, e_cols = actual.get("columns") or [], expected.get("columns") or []
    if len(a_cols) != len(e_cols) or len(a_rows) != len(e_rows):
        return False
    if comparison.get("check_column_names"):
        if [c.lower() for c in a_cols] != [c.lower() for c in e_cols]:
            return False
    abs_tol = float(comparison.get("abs_tol", 1e-4))
    if not comparison.get("order_matters", False):
        # Rounding before sorting makes 0.30000000000000004 and 0.3 land in the same position.
        a_rows = _sorted_multiset(_round_floats(a_rows, 4))
        e_rows = _sorted_multiset(_round_floats(e_rows, 4))
    return deep_equal(a_rows, e_rows, abs_tol=abs_tol, rel_tol=1e-6)


def outputs_match(actual: Any, expected: Any, comparison: Dict[str, Any] | None) -> bool:
    comparison = comparison or {}
    mode = comparison.get("mode", "exact")
    abs_tol = float(comparison.get("abs_tol", DEFAULT_ABS_TOL))
    rel_tol = float(comparison.get("rel_tol", DEFAULT_REL_TOL))
    if mode == "sql_rows":
        return _sql_equal(actual, expected, comparison)
    if mode == "text":
        return normalise_text(actual) == normalise_text(expected)
    if mode in ("unordered", "unordered_nested"):
        if not isinstance(actual, list) or not isinstance(expected, list) or len(actual) != len(expected):
            return False
        if mode == "unordered_nested":
            actual = [_sorted_multiset(v) if isinstance(v, list) else v for v in actual]
            expected = [_sorted_multiset(v) if isinstance(v, list) else v for v in expected]
        return deep_equal(_sorted_multiset(_round_floats(actual)), _sorted_multiset(_round_floats(expected)),
                          abs_tol, rel_tol)
    return deep_equal(actual, expected, abs_tol, rel_tol)


def normalise_text(value: Any) -> str:
    """Program output comparison: CRLF/CR -> LF, trailing spaces per line and trailing blank lines ignored."""
    if not isinstance(value, str):
        return ""
    lines = value.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return "\n".join(line.rstrip() for line in lines).rstrip("\n")
