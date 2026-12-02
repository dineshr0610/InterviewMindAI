#!/usr/bin/env bash
# Triage a `ps -eo pid,ppid,stat,etimes,comm` snapshot: zombie parents and processes stuck in D state.
export LC_ALL=C
TAB=$(printf '\t')
awk '
NR == 1 { limit = $1 + 0; next }
NF < 5 || $1 !~ /^[0-9]+$/ || $2 !~ /^[0-9]+$/ || $4 !~ /^[0-9]+$/ { next }
{
  pid = $1 + 0
  comm = $5; for (i = 6; i <= NF; i++) comm = comm " " $i
  name[pid] = comm
  if ($3 ~ /^Z/) z[$2 + 0]++
  else if ($3 ~ /^D/ && $4 + 0 >= limit) printf "1\t%d\t%d\tSTUCK pid=%d comm=%s elapsed=%d\n", $4, pid, pid, comm, $4
}
END {
  for (p in z) printf "0\t%d\t%d\tZOMBIES ppid=%d parent=%s count=%d\n", z[p], p, p, ((p in name) ? name[p] : "?"), z[p]
}' | sort -t "$TAB" -k1,1n -k2,2nr -k3,3n | cut -f4- | awk '{ n++; print } END { if (n == 0) print "HEALTHY" }'
