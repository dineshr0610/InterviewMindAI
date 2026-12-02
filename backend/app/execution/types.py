"""Language-neutral function signatures for coding problems.

A problem declares ``{"function": "two_sum", "params": [{"name": "nums", "type": "int[]"}, ...],
"returns": "int[]"}``. From that one declaration the engine derives, for every language, the starter code,
the harness that decodes arguments and encodes the return value, and whether the language can express the
types at all (e.g. ``json`` values are only offered in Python/JavaScript/TypeScript, 2-D arrays not in C).

Argument transport to compiled languages uses a small line protocol (:func:`encode_args_lines`) because
writing a JSON parser into every C/Java harness would be a larger attack and bug surface. Return values come
back as JSON produced by the harness and are re-validated against the declared type by the parent.
"""

from __future__ import annotations

import json
import math
import re
from typing import Any, Dict, List

SCALARS = ("int", "long", "float", "bool", "string")
ARRAYS = ("int[]", "long[]", "float[]", "bool[]", "string[]")
MATRICES = ("int[][]", "float[][]", "string[][]")
ALL_TYPES = SCALARS + ARRAYS + MATRICES + ("json",)

INT32 = (-(2 ** 31), 2 ** 31 - 1)
INT64 = (-(2 ** 63), 2 ** 63 - 1)
_IDENT = re.compile(r"^[a-z][a-z0-9_]{0,40}$")


class SignatureError(ValueError):
    pass


def element_type(type_name: str) -> str:
    return type_name[:-2]


def validate_signature(sig: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    if not isinstance(sig, dict):
        return ["signature must be an object"]
    fn = sig.get("function")
    if not isinstance(fn, str) or not _IDENT.match(fn):
        errors.append("signature.function must be snake_case")
    params = sig.get("params")
    if not isinstance(params, list) or not params:
        errors.append("signature.params must be a non-empty list")
        params = []
    seen = set()
    for p in params:
        if not isinstance(p, dict) or not _IDENT.match(str(p.get("name", ""))):
            errors.append(f"invalid parameter {p!r}")
            continue
        if p["name"] in seen:
            errors.append(f"duplicate parameter {p['name']}")
        seen.add(p["name"])
        if p.get("type") not in ALL_TYPES:
            errors.append(f"parameter {p['name']}: unknown type {p.get('type')!r}")
    if sig.get("returns") not in ALL_TYPES:
        errors.append(f"unknown return type {sig.get('returns')!r}")
    return errors


def check_value(type_name: str, value: Any, path: str = "value") -> List[str]:
    """Validate a JSON value against a declared type (used for dataset validation and harness output)."""
    if type_name == "json":
        try:
            json.dumps(value, allow_nan=False)
            return []
        except (TypeError, ValueError):
            return [f"{path}: not JSON-serialisable"]
    if type_name in ("int", "long"):
        lo, hi = INT32 if type_name == "int" else INT64
        if isinstance(value, bool) or not isinstance(value, int):
            return [f"{path}: expected {type_name}, got {type(value).__name__}"]
        return [] if lo <= value <= hi else [f"{path}: {value} out of range for {type_name}"]
    if type_name == "float":
        if isinstance(value, bool) or not isinstance(value, (int, float)) or (isinstance(value, float) and not math.isfinite(value)):
            return [f"{path}: expected finite float"]
        return []
    if type_name == "bool":
        return [] if isinstance(value, bool) else [f"{path}: expected bool"]
    if type_name == "string":
        return [] if isinstance(value, str) else [f"{path}: expected string"]
    if type_name.endswith("[]"):
        if not isinstance(value, list):
            return [f"{path}: expected list"]
        inner = element_type(type_name)
        errors: List[str] = []
        for i, item in enumerate(value):
            errors += check_value(inner, item, f"{path}[{i}]")
            if len(errors) > 5:
                break
        return errors
    return [f"{path}: unknown type {type_name}"]


def uses_json(sig: Dict[str, Any]) -> bool:
    return any(p["type"] == "json" for p in sig["params"]) or sig["returns"] == "json"


def max_depth(sig: Dict[str, Any]) -> int:
    types = [p["type"] for p in sig["params"]] + [sig["returns"]]
    return max(t.count("[]") for t in types)


# ----------------------------------------------------------------------------- naming

def camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(w[:1].upper() + w[1:] for w in rest)


# ----------------------------------------------------------------------------- line protocol

def _hex(text: str) -> str:
    return text.encode("utf-8").hex() if text else "-"


def _encode_line(type_name: str, value: Any) -> List[str]:
    if type_name in ("int", "long"):
        return [str(int(value))]
    if type_name == "float":
        return [repr(float(value))]
    if type_name == "bool":
        return ["1" if value else "0"]
    if type_name == "string":
        return [_hex(value)]
    if type_name in ARRAYS:
        inner = element_type(type_name)
        return [" ".join([str(len(value))] + [_encode_line(inner, v)[0] for v in value])]
    if type_name in MATRICES:
        inner = element_type(type_name)
        lines = [str(len(value))]
        for row in value:
            lines += _encode_line(inner, row)
        return lines
    raise SignatureError(f"type {type_name} cannot be line-encoded")


def encode_args_lines(sig: Dict[str, Any], tests: List[List[Any]], nonce: str) -> bytes:
    """Stdin for the Java/C/C++ harnesses: nonce, test count, then each argument in declaration order."""
    lines = [nonce, str(len(tests))]
    for args in tests:
        for param, value in zip(sig["params"], args):
            lines += _encode_line(param["type"], value)
    return ("\n".join(lines) + "\n").encode("utf-8")


def normalise_result(type_name: str, value: Any) -> Any:
    """Bring a decoded harness result to its canonical JSON form (e.g. ints for float-typed values stay
    numbers, strings are left alone). Raises ``ValueError`` if it does not match the declared type."""
    if type_name == "float" and isinstance(value, int) and not isinstance(value, bool):
        value = float(value)
    if type_name in ("float[]",) and isinstance(value, list):
        value = [float(v) if isinstance(v, int) and not isinstance(v, bool) else v for v in value]
    if type_name == "float[][]" and isinstance(value, list):
        value = [[float(v) if isinstance(v, int) and not isinstance(v, bool) else v for v in row]
                 if isinstance(row, list) else row for row in value]
    errors = check_value(type_name, value, "return value")
    if errors:
        raise ValueError(errors[0])
    return value
