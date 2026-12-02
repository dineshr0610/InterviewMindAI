#!/usr/bin/env bash
# Release notes from Conventional Commit subjects (git log --format='%H %s', newest first).
export LC_ALL=C
awk '
NR == 1 { version = $1; date = $2; next }
{
  line = $0
  sub(/^[ \t]+/, "", line); sub(/[ \t]+$/, "", line)
  sp = index(line, " ")
  if (sp == 0) next
  sha = substr(line, 1, sp - 1); subj = substr(line, sp + 1)
  if (subj !~ /^[a-z]+(\([^()]+\))?!?: .+$/) next
  match(subj, /^[a-z]+/); typ = substr(subj, 1, RLENGTH); rest = substr(subj, RLENGTH + 1)
  scope = ""
  if (substr(rest, 1, 1) == "(") { cl = index(rest, ")"); scope = substr(rest, 2, cl - 2); rest = substr(rest, cl + 1) }
  bang = 0
  if (substr(rest, 1, 1) == "!") { bang = 1; rest = substr(rest, 2) }
  desc = substr(rest, 3)
  wanted = (typ == "feat" || typ == "fix" || typ == "perf")
  if (!wanted && !bang) next
  key = typ SUBSEP scope SUBSEP desc
  if (key in seen) next
  seen[key] = 1
  text = (scope != "" ? "**" scope ":** " : "") desc " (" substr(sha, 1, 7) ")"
  if (bang) items["breaking", ++cnt["breaking"]] = text
  if (wanted) items[typ, ++cnt[typ]] = text
}
END {
  printf "## %s (%s)\n", version, date
  split("breaking feat fix perf", order, " ")
  title["breaking"] = "BREAKING CHANGES"; title["feat"] = "Features"; title["fix"] = "Bug Fixes"; title["perf"] = "Performance"
  any = 0
  for (o = 1; o <= 4; o++) {
    s = order[o]
    if (cnt[s] == 0) continue
    any = 1
    printf "\n### %s\n", title[s]
    for (i = 1; i <= cnt[s]; i++) printf "- %s\n", items[s, i]
  }
  if (!any) printf "\n_No notable changes._\n"
}'
