import copy
from collections import Counter


def check_sort(sort_fn, data):
    snapshot = copy.deepcopy(data)
    result = sort_fn(data)
    violated = []
    if data != snapshot:
        violated.append("mutates_input")
    ordered = all(result[i][0] <= result[i + 1][0] for i in range(len(result) - 1))
    permutation = Counter(map(tuple, result)) == Counter(map(tuple, snapshot))
    if not ordered:
        violated.append("not_ordered")
    if not permutation:
        violated.append("not_permutation")
    if ordered and permutation:
        def tags_by_key(pairs):
            groups = {}
            for key, tag in pairs:
                groups.setdefault(key, []).append(tag)
            return groups
        if tags_by_key(result) != tags_by_key(snapshot):
            violated.append("not_stable")
    return sorted(violated)
