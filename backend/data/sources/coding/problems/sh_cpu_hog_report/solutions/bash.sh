#!/usr/bin/env bash
# Report processes above a CPU threshold, busiest first, ties by PID.
export LC_ALL=C
tab=$(printf '\t')
out=$(awk 'NR == 1 { limit = $1 + 0; next }
           NR == 2 { next }
           NF >= 5 && $3 + 0 > limit {
             cmd = $5
             for (i = 6; i <= NF; i++) cmd = cmd " " $i
             printf "%s\t%s\t%s %s %s %s\n", $3, $1, $1, $2, $3, cmd
           }' | sort -t "$tab" -k1,1nr -k2,2n | cut -f3-)
if [ -z "$out" ]; then
  echo "none"
else
  printf '%s\n' "$out"
fi
