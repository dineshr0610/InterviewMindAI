#!/usr/bin/env bash
# Roll up file sizes to their first DEPTH path components.
export LC_ALL=C
awk 'NR == 1 { depth = $1 + 0; next }
     NF == 2 && $1 ~ /^[0-9]+$/ {
       n = split($2, part, "/")
       key = ""
       for (i = 2; i <= n && i <= depth + 1; i++) key = key "/" part[i]
       total[key] += $1
     }
     END { for (k in total) printf "%.0f %s\n", total[k], k }' \
  | sort -k1,1nr -k2,2
