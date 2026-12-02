#!/usr/bin/env bash
# Service health report from health-check probe results (latest probe per instance wins).
export LC_ALL=C
awk '
NR == 1 { slow = $1 + 0; next }
NF != 5 || $1 !~ /^[0-9]+$/ || $5 !~ /^[0-9]+$/ || ($4 != "ok" && $4 != "fail" && $4 != "timeout") { next }
{
  k = $2 " " $3
  if (!(k in t) || $1 + 0 >= t[k]) { t[k] = $1 + 0; res[k] = $4; lat[k] = $5 + 0 }
}
END {
  for (k in t) {
    split(k, p, " ")
    if (res[k] != "ok") st = res[k]; else if (lat[k] > slow) st = "slow"; else st = "healthy"
    print p[1], p[2], st
  }
}' | sort -k1,1 -k2,2 | awk '
function flush() {
  if (svc == "") return
  if (up == 0) { status = "DOWN"; rank = 0 } else if (bad == "") { status = "UP"; rank = 2 } else { status = "DEGRADED"; rank = 1 }
  printf "%d %s %s %d/%d %s\n", rank, svc, status, up, total, (bad == "" ? "-" : bad)
}
$1 != svc { flush(); svc = $1; up = 0; total = 0; bad = "" }
{
  total++
  if ($3 == "healthy" || $3 == "slow") up++
  if ($3 != "healthy") bad = bad (bad == "" ? "" : ",") $2 "(" $3 ")"
}
END { flush() }' | sort -k1,1n -k2,2 | cut -d " " -f 2-
