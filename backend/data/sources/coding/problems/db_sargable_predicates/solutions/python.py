import re


def classify_predicates(indexed_columns, predicates):
    indexed = set(indexed_columns)
    out = []
    for p in predicates:
        tokens = p.split(" ")
        lhs = tokens[0]
        if tokens[1] == "NOT":
            op, rhs = "NOT LIKE", " ".join(tokens[3:])
        else:
            op, rhs = tokens[1], " ".join(tokens[2:])
        m = re.fullmatch(r"[A-Za-z_]+\((\w+)\)", lhs)
        if m:
            column, bare = m.group(1), False
        else:
            column = re.match(r"\w+", lhs).group(0)
            bare = column == lhs
        if column not in indexed:
            out.append("NO_INDEX")
        elif not bare or op in ("<>", "!=", "NOT LIKE"):
            out.append("NON_SARGABLE")
        elif op == "LIKE" and (len(rhs) < 3 or rhs[1] in "%_"):
            out.append("NON_SARGABLE")
        else:
            out.append("SEEK")
    return out
