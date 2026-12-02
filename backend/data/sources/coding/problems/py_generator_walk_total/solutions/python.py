def walk(tree, prefix=""):
    total = 0
    for name, entry in sorted(tree.items()):
        if isinstance(entry, int):
            total += entry
            yield prefix + name
        else:
            total += yield from walk(entry, prefix + name + "/")
    return total
