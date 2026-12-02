import re
import sys
from datetime import datetime

EPOCH = datetime(1970, 1, 1)
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\Z")
started, ended = {}, {}
for line in sys.stdin:
    fields = line.split()
    if len(fields) < 3 or not STAMP.match(fields[0]):
        continue
    if not fields[1].startswith("deploy=") or not fields[2].startswith("event="):
        continue
    deploy, event = fields[1][len("deploy="):], fields[2][len("event="):]
    if not deploy:
        continue
    ts = fields[0]
    moment = datetime(int(ts[0:4]), int(ts[5:7]), int(ts[8:10]), int(ts[11:13]), int(ts[14:16]), int(ts[17:19]))
    seconds = (moment - EPOCH).total_seconds()
    if event == "start":
        started[deploy] = seconds
    elif event in ("finish", "fail"):
        ended[deploy] = (event, seconds)
for deploy in sorted(started):
    if deploy in ended:
        event, seconds = ended[deploy]
        outcome = "success" if event == "finish" else "failed"
        print(f"{deploy} {outcome} {int(seconds - started[deploy])}s")
    else:
        print(f"{deploy} running")
