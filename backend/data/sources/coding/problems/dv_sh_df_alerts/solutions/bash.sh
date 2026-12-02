#!/usr/bin/env bash
# Disk-usage alerts from concatenated `df -P -k` snapshots.
export LC_ALL=C
TAB=$(printf '\t')
awk '
NR == 1 { warn = $1 + 0; crit = $2 + 0; next }
NF == 0 { next }
NF == 3 && $1 == "==" && $3 == "==" { host = $2; next }
$1 == "Filesystem" || NF < 6 || host == "" { next }
$1 == "tmpfs" || $1 == "devtmpfs" || $1 == "overlay" || $1 == "shm" || $1 == "udev" { next }
{
  used = $3 + 0; avail = $4 + 0; total = used + avail
  if (total == 0 || ((host SUBSEP $1) in seen)) next
  seen[host, $1] = 1
  mount = $6
  for (i = 7; i <= NF; i++) mount = mount " " $i
  pct = int((used * 100 + total - 1) / total)
  if (pct >= crit) printf "0\t%d\t%s\t%s\tCRIT\n", pct, host, mount
  else if (pct >= warn) printf "1\t%d\t%s\t%s\tWARN\n", pct, host, mount
}' | sort -t "$TAB" -k1,1n -k2,2nr -k3,3 -k4,4 | awk -F '\t' '
{ n++; printf "%s %s %s %d%%\n", $5, $3, $4, $2 }
END { if (n == 0) print "OK" }'
