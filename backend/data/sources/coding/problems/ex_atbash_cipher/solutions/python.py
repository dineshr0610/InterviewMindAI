def atbash_encode(phrase: str) -> str:
    kept = []
    for ch in phrase.lower():
        if "a" <= ch <= "z":
            kept.append(chr(ord("z") - (ord(ch) - ord("a"))))
        elif "0" <= ch <= "9":
            kept.append(ch)
    return " ".join("".join(kept[i:i + 5]) for i in range(0, len(kept), 5))
