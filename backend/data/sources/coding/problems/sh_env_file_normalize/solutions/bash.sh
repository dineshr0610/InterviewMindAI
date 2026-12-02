#!/usr/bin/env bash
# Normalise an env file: KEY=VALUE pairs sorted by key, last assignment wins.
export LC_ALL=C
awk '
function trim(s) { sub(/^[ \t]+/, "", s); sub(/[ \t]+$/, "", s); return s }
{
  line = trim($0)
  if (line == "" || substr(line, 1, 1) == "#") next
  if (substr(line, 1, 7) == "export ") line = trim(substr(line, 8))
  eq = index(line, "=")
  if (eq == 0) { bad = bad (bad == "" ? "" : " ") NR; next }
  key = trim(substr(line, 1, eq - 1))
  value = trim(substr(line, eq + 1))
  if (key !~ /^[A-Za-z_][A-Za-z0-9_]*$/) { bad = bad (bad == "" ? "" : " ") NR; next }
  first = substr(value, 1, 1); last = substr(value, length(value), 1)
  if (length(value) >= 2 && first == last && (first == "\"" || first == "\047"))
    value = substr(value, 2, length(value) - 2)
  kv[key] = value
}
END {
  cmd = "sort -t= -k1,1"
  for (k in kv) print k "=" kv[k] | cmd
  close(cmd)
  if (bad != "") print "invalid lines: " bad
}'
