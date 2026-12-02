function scanSecrets(text) {
  const SUFFIXES = ["password", "passwd", "secret", "token", "api_key", "apikey", "private_key"];
  const isPlaceholder = (v) =>
    v === "" || v === "null" || v === "~" ||
    (v.startsWith("${") && v.endsWith("}")) ||
    (v.startsWith("{{") && v.endsWith("}}")) ||
    (v.startsWith("<") && v.endsWith(">")) ||
    /^\*+$/.test(v);
  const unquote = (v) => (v.length >= 2 && v[0] === v[v.length - 1] && (v[0] === '"' || v[0] === "'")) ? v.slice(1, -1) : v;
  const isWordChar = (c) => c !== undefined && /[A-Za-z0-9]/.test(c);

  // Token rules implemented by scanning, independently of the reference regexes.
  function hasAwsKey(line) {
    for (let i = 0; i + 20 <= line.length; i++) {
      const p = line.slice(i, i + 4);
      if (p !== "AKIA" && p !== "ASIA") continue;
      if (isWordChar(line[i - 1])) continue;
      const body = line.slice(i + 4, i + 20);
      if (!/^[A-Z0-9]{16}$/.test(body)) continue;
      if (isWordChar(line[i + 20])) continue;
      return true;
    }
    return false;
  }
  function hasGithubToken(line) {
    let i = line.indexOf("ghp_");
    while (i >= 0) {
      const before = line[i - 1];
      const ok = !(before !== undefined && /[A-Za-z0-9_]/.test(before)) &&
        /^[A-Za-z0-9]{36}$/.test(line.slice(i + 4, i + 40)) && !isWordChar(line[i + 40]);
      if (ok) return true;
      i = line.indexOf("ghp_", i + 1);
    }
    return false;
  }
  function hasPrivateKey(line) {
    let i = line.indexOf("-----BEGIN ");
    while (i >= 0) {
      const end = line.indexOf("PRIVATE KEY-----", i);
      if (end >= 0) {
        const middle = line.slice(i + 11, end); // words like "RSA " or "OPENSSH " (each upper-case + one space)
        if (/^([A-Z]+ )*$/.test(middle)) return true;
      }
      i = line.indexOf("-----BEGIN ", i + 1);
    }
    return false;
  }
  function assignment(line) {
    const m = /^\s*(?:export\s+)?(["']?)([A-Za-z0-9_.-]+)\1\s*[:=]\s*([\s\S]*)$/.exec(line);
    if (!m) return false;
    const key = m[2].toLowerCase();
    if (!SUFFIXES.some((s) => key.endsWith(s))) return false;
    return !isPlaceholder(unquote(m[3].trim()));
  }
  function urlCreds(line) {
    const re = /[a-z][a-z0-9+.-]*:\/\/[^/\s:@]+:([^/\s@]+)@/g;
    let m;
    while ((m = re.exec(line)) !== null) {
      if (!isPlaceholder(m[1])) return true;
    }
    return false;
  }

  const out = [];
  text.split("\n").forEach((line, idx) => {
    if (line.includes("scan:ignore")) return;
    const rules = [];
    if (hasAwsKey(line)) rules.push("aws-access-key");
    if (assignment(line)) rules.push("credential-assignment");
    if (hasGithubToken(line)) rules.push("github-token");
    if (hasPrivateKey(line)) rules.push("private-key");
    if (urlCreds(line)) rules.push("url-credentials");
    for (const r of rules) out.push(`${idx + 1} ${r}`);
  });
  return out;
}
