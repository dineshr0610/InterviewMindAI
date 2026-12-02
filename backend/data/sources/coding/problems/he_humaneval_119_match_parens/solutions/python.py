def match_parens(lst):
    def balanced(s):
        depth = 0
        for ch in s:
            depth += 1 if ch == "(" else -1
            if depth < 0:
                return False
        return depth == 0

    a, b = lst[0], lst[1]
    return "Yes" if balanced(a + b) or balanced(b + a) else "No"
