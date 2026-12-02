def is_isogram(phrase: str) -> bool:
    seen = set()
    for ch in phrase.lower():
        if ch in " -":
            continue
        if ch in seen:
            return False
        seen.add(ch)
    return True
