import dataclasses
import types
import typing


def _check(tp, value, path, errors):
    origin, args = typing.get_origin(tp), typing.get_args(tp)
    if tp is type(None) or tp is None:
        if value is not None:
            errors.append(f"{path}: type")
    elif origin is typing.Union or origin is types.UnionType:
        for member in args:
            scratch = []
            _check(member, value, path, scratch)
            if not scratch:
                return
        errors.append(f"{path}: type")
    elif origin is typing.Literal:
        if not any(type(value) is type(opt) and value == opt for opt in args):
            errors.append(f"{path}: type")
    elif origin is list:
        if not isinstance(value, list):
            errors.append(f"{path}: type")
            return
        for i, item in enumerate(value):
            _check(args[0], item, f"{path}[{i}]", errors)
    elif origin is dict:
        if not isinstance(value, dict):
            errors.append(f"{path}: type")
            return
        for key, item in value.items():
            if not isinstance(key, str):
                errors.append(f"{path}: type")
                continue
            _check(args[1], item, f"{path}.{key}", errors)
    elif dataclasses.is_dataclass(tp):
        _check_model(tp, value, path + ".", errors, path)
    elif tp is int:
        if not isinstance(value, int) or isinstance(value, bool):
            errors.append(f"{path}: type")
    elif tp is float:
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            errors.append(f"{path}: type")
    elif not isinstance(value, tp):
        errors.append(f"{path}: type")


def _check_model(model, data, prefix, errors, here):
    if not isinstance(data, dict):
        errors.append(f"{here}: type")
        return
    hints = typing.get_type_hints(model)
    fields = {f.name: f for f in dataclasses.fields(model)}
    for name, f in fields.items():
        if name not in data:
            if f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING:
                errors.append(f"{prefix}{name}: missing")
            continue
        _check(hints[name], data[name], prefix + name, errors)
    for key in data:
        if key not in fields:
            errors.append(f"{prefix}{key}: unexpected")


def validate(model, data):
    errors = []
    _check_model(model, data, "", errors, "$")
    return errors
