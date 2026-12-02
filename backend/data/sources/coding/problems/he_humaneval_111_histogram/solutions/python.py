from collections import Counter


def histogram(test):
    counts = Counter(tok for tok in test.split(" ") if tok)
    if not counts:
        return {}
    top = max(counts.values())
    return {letter: c for letter, c in counts.items() if c == top}
