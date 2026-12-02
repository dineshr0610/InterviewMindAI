def is_nested(brackets):
    opens = [i for i, ch in enumerate(brackets) if ch == "["]
    closes = [i for i, ch in enumerate(brackets) if ch == "]"]
    if len(opens) < 2 or len(closes) < 2:
        return False
    return opens[1] < closes[-2]
