import sys

lines = sys.stdin.read().split("\n")
threshold = float(lines[0])
rows = []
for line in lines[2:]:
    fields = line.split()
    if len(fields) < 5:
        continue
    cpu = float(fields[2])
    if cpu > threshold:
        rows.append((-cpu, int(fields[0]), " ".join(fields[:3] + [" ".join(fields[4:])])))
rows.sort()
if not rows:
    print("none")
for row in rows:
    print(row[2])
