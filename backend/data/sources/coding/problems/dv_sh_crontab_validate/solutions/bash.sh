#!/usr/bin/env bash
# Validate the schedule part of every crontab entry.
export LC_ALL=C
awk '
BEGIN {
  split("minute hour day-of-month month day-of-week", fname, " ")
  split("0 0 1 1 0", lo, " "); split("59 23 31 12 7", hi, " ")
  split("jan feb mar apr may jun jul aug sep oct nov dec", m, " ")
  for (i = 1; i <= 12; i++) nm[4, m[i]] = i
  split("sun mon tue wed thu fri sat", d, " ")
  for (i = 1; i <= 7; i++) nm[5, d[i]] = i - 1
  split("@reboot @yearly @annually @monthly @weekly @daily @midnight @hourly", mac, " ")
  for (i in mac) macro[mac[i]] = 1
}
function val(tok, k,    v) {
  if (tok ~ /^[0-9]+$/) { v = tok + 0; return (v >= lo[k] && v <= hi[k]) ? v : -1 }
  if ((k SUBSEP tolower(tok)) in nm) return nm[k, tolower(tok)]
  return -1
}
function valid(field, k,    n, items, i, item, base, step, s, a, b, va, vb, hasstep) {
  n = split(field, items, ",")
  for (i = 1; i <= n; i++) {
    item = items[i]; base = item; hasstep = 0
    s = index(item, "/")
    if (s > 0) {
      base = substr(item, 1, s - 1); step = substr(item, s + 1); hasstep = 1
      if (step !~ /^[0-9]+$/ || step + 0 == 0) return 0
    }
    if (base == "*") continue
    s = index(base, "-")
    if (s > 0) {
      va = val(substr(base, 1, s - 1), k); vb = val(substr(base, s + 1), k)
      if (va < 0 || vb < 0 || va > vb) return 0
    } else if (hasstep || val(base, k) < 0) return 0
  }
  return 1
}
{
  if (NF == 0 || substr($1, 1, 1) == "#" || $1 ~ /^[A-Za-z_][A-Za-z0-9_]*=/) next
  err = ""
  if (substr($1, 1, 1) == "@") {
    if (!($1 in macro)) err = "macro"; else if (NF < 2) err = "command"
  } else if (NF < 6) err = "fields"
  else {
    for (k = 1; k <= 5; k++) if (!valid($k, k)) { err = fname[k]; break }
  }
  if (err != "") { bad++; printf "line %d: ERROR %s\n", NR, err }
  else { ok++; printf "line %d: OK\n", NR }
}
END { printf "%d valid, %d invalid\n", ok, bad }'
