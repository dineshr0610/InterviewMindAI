#!/usr/bin/env bash
# logrotate-style decision for each log file (dry run).
export LC_ALL=C
awk '
function bytes(s,    u, n) {
  u = substr(s, length(s)); n = s
  if (u ~ /[kKMG]/) n = substr(s, 1, length(s) - 1); else u = ""
  n = n + 0
  if (u == "k" || u == "K") return n * 1024
  if (u == "M") return n * 1048576
  if (u == "G") return n * 1073741824
  return n
}
NR == 1 {
  minsize = 0; hasmax = 0; hasint = 0
  for (i = 1; i <= NF; i++) {
    eq = index($i, "=")
    if (eq == 0) { flag[$i] = 1; continue }
    k = substr($i, 1, eq - 1); v = substr($i, eq + 1)
    if (k == "now") now = v + 0
    else if (k == "interval") { interval = v + 0; hasint = 1 }
    else if (k == "minsize") minsize = bytes(v)
    else if (k == "maxsize") { maxsize = bytes(v); hasmax = 1 }
  }
  next
}
NF != 3 { next }
{
  sz = $2 + 0
  if ($3 == "-") due = 1
  else { age = now - $3; days = (age >= 0) ? int(age / 86400) : -int((-age + 86399) / 86400); due = (days >= interval) }
  if (sz == 0 && ("notifempty" in flag)) v = "SKIP empty"
  else if (hasmax && sz > maxsize) v = "ROTATE maxsize"
  else if (hasint && due && sz >= minsize) v = "ROTATE interval"
  else v = "KEEP"
  split(v, w, " "); c[w[1]]++
  print $1, v
}
END { printf "rotate=%d skip=%d keep=%d\n", c["ROTATE"], c["SKIP"], c["KEEP"] }'
