import sys

counts = {c: 0 for c in "12345"}
for line in sys.stdin:
    fields = line.split()
    if len(fields) != 6:
        continue
    status = fields[4]
    if len(status) == 3 and status.isdigit() and status[0] in counts:
        counts[status[0]] += 1
for c in "12345":
    print(f"{c}xx {counts[c]}")
