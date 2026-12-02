import heapq


def pq_search(codebooks, codes, query, m, k):
    ksub = len(codebooks) // m
    s = len(query) // m
    table = []
    for j in range(m):
        sub = query[j * s:(j + 1) * s]
        row = []
        for c in range(ksub):
            entry = codebooks[j * ksub + c]
            row.append(sum((a - b) * (a - b) for a, b in zip(sub, entry)))
        table.append(row)
    scored = ((sum(table[j][code[j]] for j in range(m)), i) for i, code in enumerate(codes))
    return [i for _, i in heapq.nsmallest(k, scored)]
