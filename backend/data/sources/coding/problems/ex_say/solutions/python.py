SMALL = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
         "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]


def below_thousand(n):
    words = []
    if n >= 100:
        words.append(SMALL[n // 100] + " hundred")
        n %= 100
    if n >= 20:
        words.append(TENS[n // 10] + ("-" + SMALL[n % 10] if n % 10 else ""))
    elif n > 0:
        words.append(SMALL[n])
    return " ".join(words)


def say_number(number: int) -> str:
    if number == 0:
        return "zero"
    parts = []
    for scale, name in ((10 ** 9, "billion"), (10 ** 6, "million"), (10 ** 3, "thousand"), (1, "")):
        group = number // scale % 1000
        if group:
            parts.append(below_thousand(group) + (" " + name if name else ""))
    return " ".join(parts)
