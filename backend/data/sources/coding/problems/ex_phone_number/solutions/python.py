def clean(phrase):
    if any(ch.isalpha() for ch in phrase):
        return "error: letters not permitted"
    if any(not (ch.isdigit() or ch in " ()-.+") for ch in phrase):
        return "error: punctuations not permitted"
    digits = "".join(ch for ch in phrase if ch.isdigit())
    if len(digits) < 10:
        return "error: must not be fewer than 10 digits"
    if len(digits) > 11:
        return "error: must not be greater than 11 digits"
    if len(digits) == 11:
        if digits[0] != "1":
            return "error: 11 digits must start with 1"
        digits = digits[1:]
    names = {"0": "zero", "1": "one"}
    if digits[0] in names:
        return "error: area code cannot start with " + names[digits[0]]
    if digits[3] in names:
        return "error: exchange code cannot start with " + names[digits[3]]
    return digits
