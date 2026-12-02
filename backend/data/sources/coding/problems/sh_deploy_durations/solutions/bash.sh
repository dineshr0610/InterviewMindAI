#!/usr/bin/env bash
# Deployment durations from timestamped events (UTC), sorted by deploy id.
export LC_ALL=C
awk '
function days(y, m, d,    era, yoe, mp, doy, doe) {
  if (m <= 2) y -= 1
  era = int(y / 400); yoe = y - era * 400
  mp = (m + 9) % 12
  doy = int((153 * mp + 2) / 5) + d - 1
  doe = yoe * 365 + int(yoe / 4) - int(yoe / 100) + doy
  return era * 146097 + doe
}
function epoch(ts) {
  return days(substr(ts, 1, 4) + 0, substr(ts, 6, 2) + 0, substr(ts, 9, 2) + 0) * 86400 \
         + substr(ts, 12, 2) * 3600 + substr(ts, 15, 2) * 60 + substr(ts, 18, 2)
}
NF >= 3 && $1 ~ /^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]Z$/ \
  && substr($2, 1, 7) == "deploy=" && substr($3, 1, 6) == "event=" {
  id = substr($2, 8); ev = substr($3, 7)
  if (id == "") next
  if (ev == "start") start[id] = epoch($1)
  else if (ev == "finish" || ev == "fail") { kind[id] = ev; stop[id] = epoch($1) }
}
END {
  for (id in start) {
    if (id in kind) printf "%s %s %.0fs\n", id, (kind[id] == "finish" ? "success" : "failed"), stop[id] - start[id]
    else printf "%s running\n", id
  }
}' | sort -k1,1
