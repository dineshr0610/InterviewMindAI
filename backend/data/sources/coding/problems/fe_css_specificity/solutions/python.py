import string

NAME_CHARS = set(string.ascii_letters + string.digits + "-_")
LEGACY_PSEUDO_ELEMENTS = {"before", "after", "first-line", "first-letter"}


def _specificity(sel):
    a = b = c = 0
    i, n = 0, len(sel)

    def name_end(j):
        while j < n and sel[j] in NAME_CHARS:
            j += 1
        return j

    while i < n:
        ch = sel[i]
        if ch == "#":
            a += 1
            i = name_end(i + 1)
        elif ch == ".":
            b += 1
            i = name_end(i + 1)
        elif ch == "[":
            b += 1
            i = sel.index("]", i) + 1
        elif ch == ":":
            if i + 1 < n and sel[i + 1] == ":":
                c += 1
                i = name_end(i + 2)
            else:
                j = name_end(i + 1)
                if sel[i + 1:j].lower() in LEGACY_PSEUDO_ELEMENTS:
                    c += 1
                else:
                    b += 1
                i = j
            if i < n and sel[i] == "(":
                i = sel.index(")", i) + 1
        elif ch in NAME_CHARS:
            j = name_end(i)
            if not (j < n and sel[j] == "|"):   # 'ns|' is a namespace prefix, not a type selector
                c += 1
            i = j
        else:                      # combinators, whitespace, '*' and '|'
            i += 1
    return [a, b, c]


def selector_specificity(selectors):
    return [_specificity(s) for s in selectors]
