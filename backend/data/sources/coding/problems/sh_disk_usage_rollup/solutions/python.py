import sys

lines = sys.stdin.read().split("\n")
depth = int(lines[0].strip())
totals = {}
for line in lines[1:]:
    fields = line.split()
    if len(fields) != 2 or not fields[0].isdigit():
        continue
    parts = fields[1].split("/")[1:]
    key = "/" + "/".join(parts[:depth])
    totals[key] = totals.get(key, 0) + int(fields[0])
for key, total in sorted(totals.items(), key=lambda kv: (-kv[1], kv[0])):
    print(total, key)
