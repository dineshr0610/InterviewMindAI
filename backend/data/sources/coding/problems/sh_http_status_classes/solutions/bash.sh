#!/usr/bin/env bash
# Count requests per HTTP status class; malformed lines are skipped.
export LC_ALL=C
awk 'NF == 6 && $5 ~ /^[1-5][0-9][0-9]$/ { count[substr($5, 1, 1)]++ }
     END { for (c = 1; c <= 5; c++) printf "%dxx %d\n", c, count[c] + 0 }'
