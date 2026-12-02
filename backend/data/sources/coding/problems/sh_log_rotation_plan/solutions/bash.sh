#!/usr/bin/env bash
# Plan a log rotation: highest index first so no file is overwritten.
export LC_ALL=C
read -r base keep
indices=$(awk -v base="$base" '
  NF == 0 { next }
  $1 == base { print 0; next }
  substr($1, 1, length(base) + 1) == (base ".") {
    rest = substr($1, length(base) + 2)
    if (rest ~ /^[1-9][0-9]*$/) print rest
  }' | sort -nr)
if [ -z "$indices" ]; then
  echo "nothing to rotate"
  exit 0
fi
while read -r i; do
  if [ "$i" -eq 0 ]; then name="$base"; else name="$base.$i"; fi
  if [ "$i" -ge "$keep" ]; then
    echo "delete $name"
  else
    echo "mv $name $base.$((i + 1))"
  fi
done <<< "$indices"
