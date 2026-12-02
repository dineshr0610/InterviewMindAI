def make_validators(rules):
    validators = []
    for field, low, high in rules:
        def check(record, field=field, low=low, high=high):
            value = record.get(field)
            return (isinstance(value, (int, float)) and not isinstance(value, bool)
                    and low <= value <= high)
        validators.append(check)
    return validators


def failed_fields(record, rules):
    checks = make_validators(rules)
    return [rule[0] for rule, check in zip(rules, checks) if not check(record)]


def make_handlers(names):
    handlers = {}
    for index, name in enumerate(names):
        def handler(payload, name=name, index=index):
            return f"{name}#{index}:{payload}"
        handlers[name] = handler
    return handlers


def make_scalers(factors):
    return [lambda x, f=f: x * f for f in factors]
