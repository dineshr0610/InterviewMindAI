OPS = {"plus": lambda a, b: a + b, "minus": lambda a, b: a - b,
       "multiplied": lambda a, b: a * b, "divided": lambda a, b: int(a / b)}


def _is_int(t):
    return t.lstrip("-").isdigit() and t.count("-") <= 1 and (t[0] != "-" or len(t) > 1)


def answer(question):
    if not question.startswith("What is"):
        return "error: unknown operation"
    body = question[len("What is"):].strip()
    if body.endswith("?"):
        body = body[:-1]
    words = body.split()
    tokens = []
    i = 0
    while i < len(words):
        w = words[i]
        if w in ("multiplied", "divided") and i + 1 < len(words) and words[i + 1] == "by":
            tokens.append(w)
            i += 2
            continue
        if w in ("plus", "minus") or _is_int(w):
            tokens.append(w)
            i += 1
            continue
        return "error: unknown operation"
    if not tokens or not _is_int(tokens[0]):
        return "error: syntax error"
    acc = int(tokens[0])
    i = 1
    while i < len(tokens):
        op = tokens[i]
        if op not in OPS or i + 1 >= len(tokens) or not _is_int(tokens[i + 1]):
            return "error: syntax error"
        acc = OPS[op](acc, int(tokens[i + 1]))
        i += 2
    return str(acc)
