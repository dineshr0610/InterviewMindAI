#!/usr/bin/env bash
# Audit passwd/group style data for risky accounts.
export LC_ALL=C
input=$(cat)
TAB=$(printf '\t')
{
  # Per-record findings: rank<TAB>numeric key<TAB>text
  printf '%s\n' "$input" | awk '
  $0 == "---" { grp = 1; next }
  $0 ~ /^[ \t]*$/ { next }
  !grp {
    n = split($0, f, ":")
    if (n != 7 || f[3] !~ /^[0-9]+$/ || f[4] !~ /^[0-9]+$/) next
    nu++; un[nu] = f[1]; upw[nu] = f[2]; uid[nu] = f[3] + 0; ugid[nu] = f[4] + 0; ush[nu] = f[7]; isuser[f[1]] = 1
    next
  }
  {
    n = split($0, f, ":")
    if (n != 4 || f[3] !~ /^[0-9]+$/) next
    gids[f[3] + 0] = 1
    gn++; gname[gn] = f[1]; gmem[gn] = f[4]
  }
  END {
    for (i = 1; i <= nu; i++) {
      if (uid[i] == 0 && un[i] != "root") printf "0\t0\tUID0 %s\n", un[i]
      if (upw[i] == "") printf "2\t0\tNOPASS %s\n", un[i]
      if (!(ugid[i] in gids)) printf "3\t0\tBADGID %s %d\n", un[i], ugid[i]
      s = ush[i]
      if (uid[i] > 0 && uid[i] < 1000 && s != "/usr/sbin/nologin" && s != "/sbin/nologin" && s != "/bin/false" && s != "/usr/bin/false")
        printf "5\t0\tSHELL %s %s\n", un[i], s
    }
    for (i = 1; i <= gn; i++) {
      m = split(gmem[i], mem, ",")
      for (j = 1; j <= m; j++) if (mem[j] != "" && !(mem[j] in isuser)) printf "4\t0\tGHOST %s %s\n", gname[i], mem[j]
    }
  }'
  # Duplicate UIDs: list distinct names per uid in byte order
  printf '%s\n' "$input" | awk -F: '
  $0 == "---" { exit }
  NF == 7 && $3 ~ /^[0-9]+$/ && $4 ~ /^[0-9]+$/ { print ($3 + 0) "\t" $1 }' | sort -t "$TAB" -k1,1n -k2,2 -u | awk -F '\t' '
  function flush() { if (cnt > 1) printf "1\t%d\tDUPUID %d %s\n", cur, cur, names }
  NR == 1 || $1 != cur { if (NR > 1) flush(); cur = $1; cnt = 0; names = "" }
  { cnt++; names = names (names == "" ? "" : ",") $2 }
  END { if (NR > 0) flush() }'
} | sort -t "$TAB" -k1,1n -k2,2n -k3,3 -u | cut -f3- | awk '{ n++; print } END { if (n == 0) print "CLEAN" }'
