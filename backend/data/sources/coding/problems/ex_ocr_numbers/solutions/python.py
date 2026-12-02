DIGITS = {
    " _ | ||_|   ": "0", "     |  |   ": "1", " _  _||_    ": "2", " _  _| _|   ": "3", "   |_|  |   ": "4",
    " _ |_  _|   ": "5", " _ |_ |_|   ": "6", " _   |  |   ": "7", " _ |_||_|   ": "8", " _ |_| _|   ": "9",
}


def convert(rows):
    if len(rows) % 4:
        return "error: Number of input lines is not a multiple of four"
    if any(len(r) % 3 for r in rows):
        return "error: Number of input columns is not a multiple of three"
    lines = []
    for top in range(0, len(rows), 4):
        band = rows[top:top + 4]
        digits = []
        for c in range(0, len(band[0]), 3):
            digits.append(DIGITS.get("".join(r[c:c + 3] for r in band), "?"))
        lines.append("".join(digits))
    return ",".join(lines)
