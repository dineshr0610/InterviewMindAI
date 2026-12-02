#!/usr/bin/env bash
# Render a config template with ${VAR}, ${VAR:-default}, ${VAR-default} and $$ (shell parameter expansion rules).
export LC_ALL=C
awk '
function render(s,    out, p, rest, c, cl, expr, name, tail) {
  out = ""
  while ((p = index(s, "$")) > 0) {
    out = out substr(s, 1, p - 1)
    rest = substr(s, p + 1)
    c = substr(rest, 1, 1)
    if (c == "$") { out = out "$"; s = substr(rest, 2); continue }
    if (c != "{") { out = out "$"; s = rest; continue }
    cl = index(rest, "}")
    if (cl == 0) { return out "$" rest }
    expr = substr(rest, 2, cl - 2)
    s = substr(rest, cl + 1)
    if (!match(expr, /^[A-Za-z_][A-Za-z0-9_]*/)) { out = out "${" expr "}"; continue }
    name = substr(expr, 1, RLENGTH); tail = substr(expr, RLENGTH + 1)
    if (tail == "") {
      if (name in val) out = out val[name]; else missing[name] = 1
    } else if (substr(tail, 1, 2) == ":-") {
      out = out (((name in val) && val[name] != "") ? val[name] : substr(tail, 3))
    } else if (substr(tail, 1, 1) == "-") {
      out = out ((name in val) ? val[name] : substr(tail, 2))
    } else {
      out = out "${" expr "}"
    }
  }
  return out s
}
!body && $0 == "---" { body = 1; next }
!body {
  t = $0; gsub(/^[ \t]+|[ \t]+$/, "", t)
  if (t == "" || substr(t, 1, 1) == "#") next
  eq = index($0, "=")
  if (eq > 1) { k = substr($0, 1, eq - 1); if (k ~ /^[A-Za-z_][A-Za-z0-9_]*$/) val[k] = substr($0, eq + 1) }
  next
}
{ lines[++n] = render($0) }
END {
  for (k in missing) { bad = 1 }
  if (bad) {
    m = 0
    for (k in missing) names[++m] = k
    for (i = 2; i <= m; i++) { v = names[i]; j = i - 1; while (j > 0 && names[j] > v) { names[j + 1] = names[j]; j-- } names[j + 1] = v }
    msg = names[1]; for (i = 2; i <= m; i++) msg = msg ", " names[i]
    print "ERROR: undefined variable(s): " msg
    exit
  }
  for (i = 1; i <= n; i++) print lines[i]
}'
