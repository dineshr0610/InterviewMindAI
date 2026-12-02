def can_chain(dominoes):
    if not dominoes:
        return True
    n = len(dominoes)
    used = [False] * n

    def dfs(first, end, placed):
        if placed == n:
            return first == end
        tried = set()
        for i, (a, b) in enumerate(dominoes):
            if used[i]:
                continue
            for x, y in ((a, b), (b, a)):
                if x == end and (x, y) not in tried:
                    tried.add((x, y))
                    used[i] = True
                    if dfs(first, y, placed + 1):
                        return True
                    used[i] = False
        return False

    used[0] = True
    a, b = dominoes[0]
    return dfs(a, b, 1)
