VALUES = {}
for letters, value in (("AEIOULNRST", 1), ("DG", 2), ("BCMP", 3), ("FHVWY", 4), ("K", 5), ("JX", 8), ("QZ", 10)):
    for ch in letters:
        VALUES[ch] = value


def scrabble_score(word: str) -> int:
    return sum(VALUES.get(ch, 0) for ch in word.upper())
