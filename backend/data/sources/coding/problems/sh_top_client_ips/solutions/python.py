import sys
from collections import Counter

hits = Counter()
for line in sys.stdin:
    fields = line.split()
    if fields:
        hits[fields[0]] += 1
for ip, n in sorted(hits.items(), key=lambda kv: (-kv[1], kv[0]))[:3]:
    print(ip, n)
