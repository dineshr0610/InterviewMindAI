def raindrops(number: int) -> str:
    sounds = []
    for divisor, sound in ((3, "Pling"), (5, "Plang"), (7, "Plong")):
        if number % divisor == 0:
            sounds.append(sound)
    return "".join(sounds) or str(number)
