#!/usr/bin/env bash
# Diff current vs desired deployment manifests, comparing image references the way Docker resolves them.
export LC_ALL=C
TAB=$(printf '\t')
awk '
function norm_name(name,    s, first, rest) {
  s = index(name, "/")
  if (s > 0) {
    first = substr(name, 1, s - 1); rest = substr(name, s + 1)
    if (index(first, ".") || index(first, ":") || first == "localhost") {
      if (first == "docker.io" && index(rest, "/") == 0) return "docker.io/library/" rest
      return name
    }
    return "docker.io/" name
  }
  return "docker.io/library/" name
}
function last(s, ch,    i) { for (i = length(s); i > 0; i--) if (substr(s, i, 1) == ch) return i; return 0 }
function normalize(ref,    at, name, digest, sl, co) {
  at = index(ref, "@")
  if (at > 0) {
    name = substr(ref, 1, at - 1); digest = substr(ref, at + 1)
    sl = last(name, "/"); co = last(name, ":")
    if (co > sl) name = substr(name, 1, co - 1)
    return norm_name(name) "@" digest
  }
  sl = last(ref, "/"); co = last(ref, ":")
  if (co > sl) return norm_name(substr(ref, 1, co - 1)) ":" substr(ref, co + 1)
  return norm_name(ref) ":latest"
}
NF == 1 && ($1 == "[current]" || $1 == "[desired]") { sec = $1; next }
sec == "" || NF != 3 { next }
sec == "[current]" { ci[$1] = $2; cr[$1] = $3 + 0; all[$1] = 1; next }
{ di[$1] = $2; dr[$1] = $3 + 0; all[$1] = 1 }
END {
  for (s in all) {
    if (!(s in ci)) { printf "%s\t1\t+ %s %s x%d\n", s, s, di[s], dr[s]; add++ }
    else if (!(s in di)) { printf "%s\t1\t- %s\n", s, s; rem++ }
    else {
      d = 0
      if (normalize(ci[s]) != normalize(di[s])) { printf "%s\t1\t~ %s image %s -> %s\n", s, s, ci[s], di[s]; d = 1 }
      if (cr[s] != dr[s]) { printf "%s\t2\t~ %s replicas %d -> %d\n", s, s, cr[s], dr[s]; d = 1 }
      chg += d
    }
  }
  printf "\377\t9\tSummary: %d added, %d changed, %d removed\n", add, chg, rem
}' | sort -t "$TAB" -k1,1 -k2,2n | cut -f3-
