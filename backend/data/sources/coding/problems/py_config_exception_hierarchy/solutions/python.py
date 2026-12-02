class ConfigError(Exception):
    def __init__(self, key, message):
        super().__init__(message)
        self.key = key


class MissingKeyError(ConfigError, KeyError):
    pass


class InvalidValueError(ConfigError, ValueError):
    def __init__(self, key, value, message):
        super().__init__(key, message)
        self.value = value


class UnknownKeyError(ConfigError):
    pass


_TRUE, _FALSE = {"true", "yes", "1"}, {"false", "no", "0"}


def _to_int(key, value):
    try:
        return int(value.strip())
    except ValueError as exc:
        raise InvalidValueError(key, value, f"{key}: not an integer") from exc


def parse_config(raw, schema):
    for key in sorted(raw):
        if key not in schema:
            raise UnknownKeyError(key, f"unknown key {key}")
    result = {}
    for key in sorted(schema):
        spec = schema[key]
        if key not in raw:
            if spec.get("required"):
                raise MissingKeyError(key, f"missing key {key}")
            result[key] = spec.get("default")
            continue
        value, kind = raw[key], spec["type"]
        if kind == "int":
            result[key] = _to_int(key, value)
        elif kind == "port":
            port = _to_int(key, value)
            if not 1 <= port <= 65535:
                raise InvalidValueError(key, value, f"{key}: port out of range") from None
            result[key] = port
        elif kind == "bool":
            word = value.strip().lower()
            if word in _TRUE:
                result[key] = True
            elif word in _FALSE:
                result[key] = False
            else:
                raise InvalidValueError(key, value, f"{key}: not a boolean") from None
        else:
            result[key] = value
    return result


def parse_many(raws, schema):
    results, errors = [], []
    for i, raw in enumerate(raws):
        try:
            results.append(parse_config(raw, schema))
        except ConfigError as exc:
            exc.add_note(f"config #{i}")
            errors.append(exc)
    if errors:
        raise ExceptionGroup("invalid configs", errors)
    return results
