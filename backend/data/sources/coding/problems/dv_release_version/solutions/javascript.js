function nextVersion(lastStable, lastPrerelease, commits, channel) {
  let bump = "none";
  const rank = { none: 0, patch: 1, minor: 2, major: 3 };
  const raise = (b) => { if (rank[b] > rank[bump]) bump = b; };
  for (const msg of commits) {
    const [subject, ...body] = msg.split("\n");
    const m = /^([a-z]+)(?:\(([^()]+)\))?(!)?: .+$/.exec(subject);
    if (!m) continue;
    const isBreaking = m[3] === "!" || body.some((l) => l.indexOf("BREAKING CHANGE: ") === 0 || l.indexOf("BREAKING-CHANGE: ") === 0);
    if (isBreaking) raise("major");
    else if (m[1] === "feat") raise("minor");
    else if (m[1] === "fix" || m[1] === "perf") raise("patch");
  }
  if (bump === "none") return "no release";
  let [maj, min, pat] = lastStable.replace(/^v/, "").split(".").map(Number);
  if (bump === "major" && maj === 0) bump = "minor";
  if (bump === "major") { maj += 1; min = 0; pat = 0; }
  else if (bump === "minor") { min += 1; pat = 0; }
  else pat += 1;
  const version = `${maj}.${min}.${pat}`;
  if (!channel) return version;
  const prefix = `${version}-${channel}.`;
  const prev = lastPrerelease.replace(/^v/, "");
  if (prev.slice(0, prefix.length) === prefix && /^\d+$/.test(prev.slice(prefix.length))) {
    return prefix + (Number(prev.slice(prefix.length)) + 1);
  }
  return prefix + "1";
}
