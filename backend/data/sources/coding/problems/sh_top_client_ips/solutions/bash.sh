#!/usr/bin/env bash
# Top 3 client addresses by request count, ties by address (byte order).
export LC_ALL=C
awk 'NF { hits[$1]++ } END { for (ip in hits) print hits[ip], ip }' \
  | sort -k1,1nr -k2,2 \
  | head -n 3 \
  | awk '{ print $2, $1 }'
