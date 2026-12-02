def is_pangram(sentence: str) -> bool:
    mask = 0
    for ch in sentence.lower():
        if "a" <= ch <= "z":
            mask |= 1 << (ord(ch) - ord("a"))
    return mask == (1 << 26) - 1
