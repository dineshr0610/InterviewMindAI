def check_dict_case(mapping):
    if not mapping:
        return False
    keys = list(mapping.keys())
    return all(isinstance(k, str) and k.islower() for k in keys) or all(isinstance(k, str) and k.isupper() for k in keys)
