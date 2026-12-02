import types
import typing


def _value(tp, value, path, errors):
    origin, args = typing.get_origin(tp), typing.get_args(tp)
    if origin is typing.Union or origin is types.UnionType:
        for member in args:
            scratch = []
            _value(member, value, path, scratch)
            if not scratch:
                return
        errors.append(f"{path}: type")
    elif origin is list:
        if not isinstance(value, list):
            errors.append(f"{path}: type")
            return
        for i, item in enumerate(value):
            _value(args[0], item, f"{path}[{i}]", errors)
    elif typing.is_typeddict(tp):
        _dict(tp, value, path, errors)
    elif tp is type(None):
        if value is not None:
            errors.append(f"{path}: type")
    elif tp is int:
        if not isinstance(value, int) or isinstance(value, bool):
            errors.append(f"{path}: type")
    elif tp is float:
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            errors.append(f"{path}: type")
    elif not isinstance(value, tp):
        errors.append(f"{path}: type")


def _dict(td, payload, path, errors):
    if not isinstance(payload, dict):
        errors.append(f"{path or '$'}: type")
        return
    prefix = path + "." if path else ""
    hints = typing.get_type_hints(td)
    allowed = td.__required_keys__ | td.__optional_keys__
    for key in td.__required_keys__:
        if key not in payload:
            errors.append(f"{prefix}{key}: missing")
    for key, value in payload.items():
        if key not in allowed:
            errors.append(f"{prefix}{key}: unexpected")
        else:
            _value(hints[key], value, prefix + key, errors)


def check_payload(td, payload):
    errors = []
    _dict(td, payload, "", errors)
    return errors
