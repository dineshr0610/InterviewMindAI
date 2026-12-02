_TABLE = [(3.7, "A"), (3.3, "A-"), (3.0, "B+"), (2.7, "B"), (2.3, "B-"), (2.0, "C+"),
          (1.7, "C"), (1.3, "C-"), (1.0, "D+"), (0.7, "D"), (0.0, "D-")]


def numerical_letter_grade(grades):
    out = []
    for gpa in grades:
        if gpa == 4.0:
            out.append("A+")
            continue
        for threshold, letter in _TABLE:
            if gpa > threshold:
                out.append(letter)
                break
        else:
            out.append("E")
    return out
