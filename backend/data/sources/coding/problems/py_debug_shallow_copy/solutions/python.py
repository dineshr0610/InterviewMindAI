import copy

DEFAULTS = {
    "retries": 3,
    "timeout": 2.5,
    "headers": {"Accept": "application/json", "X-Client": "core"},
    "hosts": ["api.internal"],
    "tls": {"verify": True, "ciphers": ["TLS_AES_128_GCM_SHA256"]},
}


def _merge(base, overrides):
    result = copy.deepcopy(base)
    for key, value in overrides.items():
        current = result.get(key)
        if isinstance(value, dict) and isinstance(current, dict):
            result[key] = _merge(current, value)
        elif isinstance(value, list) and isinstance(current, list):
            result[key] = current + copy.deepcopy(value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def merge_config(overrides):
    return _merge(DEFAULTS, overrides)


def make_grid(rows, cols, fill):
    return [[fill] * cols for _ in range(rows)]
