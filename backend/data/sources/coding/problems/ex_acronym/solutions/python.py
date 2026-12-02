def abbreviate(phrase: str) -> str:
    letters = []
    at_word_start = True
    for ch in phrase:
        if ch.isspace() or ch == "-":
            at_word_start = True
        elif ch.isalpha() and at_word_start:
            letters.append(ch.upper())
            at_word_start = False
    return "".join(letters)
