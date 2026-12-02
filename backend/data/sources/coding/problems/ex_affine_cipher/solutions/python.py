import math


def affine(mode, phrase, a, b):
    m = 26
    if math.gcd(a, m) != 1:
        return "error: a and m must be coprime."
    inv = pow(a, -1, m)
    out = []
    for ch in phrase.lower():
        if ch.isdigit():
            out.append(ch)
        elif "a" <= ch <= "z":
            i = ord(ch) - 97
            j = (a * i + b) % m if mode == "encode" else (inv * (i - b)) % m
            out.append(chr(97 + j))
    s = "".join(out)
    if mode == "encode":
        return " ".join(s[k:k + 5] for k in range(0, len(s), 5))
    return s
