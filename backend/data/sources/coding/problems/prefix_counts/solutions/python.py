def prefix_counts(words, queries):
    root = {}
    for word in words:
        node = root
        for ch in word:
            node = node.setdefault(ch, {})
            node["#"] = node.get("#", 0) + 1
    out = []
    for q in queries:
        node = root
        for ch in q:
            node = node.get(ch)
            if node is None:
                break
        out.append(node.get("#", 0) if node is not None else 0)
    return out
