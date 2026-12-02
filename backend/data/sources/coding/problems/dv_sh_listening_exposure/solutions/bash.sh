#!/usr/bin/env bash
# Report listening TCP sockets reachable from outside the host (from `ss -ltn` output).
export LC_ALL=C
awk '
NR == 1 {
  if (NF > 1) { n = split($2, list, ","); for (i = 1; i <= n; i++) if (list[i] != "") allow[list[i]] = 1 }
  next
}
NF < 5 || $1 != "LISTEN" { next }
{
  local = $4
  cut = 0
  for (i = length(local); i > 0; i--) if (substr(local, i, 1) == ":") { cut = i; break }
  if (cut <= 1) next
  addr = substr(local, 1, cut - 1); port = substr(local, cut + 1)
  if (substr(addr, 1, 1) == "[" && substr(addr, length(addr)) == "]") addr = substr(addr, 2, length(addr) - 2)
  p = index(addr, "%"); if (p > 0) addr = substr(addr, 1, p - 1)
  if (substr(addr, 1, 4) == "127." || addr == "::1" || substr(addr, 1, 11) == "::ffff:127.") next
  if (addr == "0.0.0.0" || addr == "*" || addr == "::") addr = "*"
  if (port in allow) next
  print port, addr
}' | sort -u | sort -k1,1n -k2,2 | awk '{ n++; print } END { if (n == 0) print "NONE" }'
