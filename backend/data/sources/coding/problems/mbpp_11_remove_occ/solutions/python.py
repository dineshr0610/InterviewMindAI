def remove_occ(s, ch):
    first = s.find(ch)
    if first == -1:
        return s
    last = s.rfind(ch)
    return "".join(c for i, c in enumerate(s) if i != first and i != last)
