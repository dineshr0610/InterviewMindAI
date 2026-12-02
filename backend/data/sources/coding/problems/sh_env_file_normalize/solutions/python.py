import re
import sys

KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
values = {}
invalid = []
for number, raw in enumerate(sys.stdin.read().split("\n"), start=1):
    line = raw.strip(" \t")
    if not line or line.startswith("#"):
        continue
    if line.startswith("export "):
        line = line[len("export "):].lstrip(" \t")
    if "=" not in line:
        invalid.append(number)
        continue
    key, value = line.split("=", 1)
    key, value = key.strip(" \t"), value.strip(" \t")
    if not KEY.match(key):
        invalid.append(number)
        continue
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    values[key] = value
for key in sorted(values):
    print(f"{key}={values[key]}")
if invalid:
    print("invalid lines: " + " ".join(map(str, invalid)))
