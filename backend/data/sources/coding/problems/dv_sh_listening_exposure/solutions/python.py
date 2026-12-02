import sys

lines = sys.stdin.read().split("\n")
head = lines[0].split()
allowed = set()
if len(head) > 1:
    allowed = {p for p in head[1].split(",") if p}
found = set()
for line in lines[1:]:
    f = line.split()
    if len(f) < 5 or f[0] != "LISTEN":
        continue
    local = f[3]
    cut = local.rfind(":")
    if cut <= 0:
        continue
    addr, port = local[:cut], local[cut + 1:]
    if addr.startswith("[") and addr.endswith("]"):
        addr = addr[1:-1]
    if "%" in addr:
        addr = addr[:addr.index("%")]
    if addr.startswith("127.") or addr == "::1" or addr.startswith("::ffff:127."):
        continue
    if addr in ("0.0.0.0", "*", "::"):
        addr = "*"
    if port in allowed:
        continue
    found.add((int(port), addr))
if not found:
    print("NONE")
for port, addr in sorted(found, key=lambda x: (x[0], x[1].encode())):
    print(port, addr)
