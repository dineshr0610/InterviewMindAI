import sys

lines = sys.stdin.read().split("\n")
base, keep = lines[0].split()
keep = int(keep)
indices = []
for raw in lines[1:]:
    name = raw.strip()
    if name == base:
        indices.append(0)
    elif name.startswith(base + "."):
        rest = name[len(base) + 1:]
        if rest.isdigit() and rest[0] != "0":
            indices.append(int(rest))
if not indices:
    print("nothing to rotate")
for i in sorted(indices, reverse=True):
    name = base if i == 0 else f"{base}.{i}"
    if i >= keep:
        print(f"delete {name}")
    else:
        print(f"mv {name} {base}.{i + 1}")
