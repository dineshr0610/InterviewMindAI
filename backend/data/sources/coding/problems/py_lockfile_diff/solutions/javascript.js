function parseLock(text) {
  const pins = new Map();
  const lines = [];
  let carry = "";
  for (const raw of text.split("\n")) {
    const trimmed = raw.replace(/\s+$/, "");
    if (trimmed.endsWith("\\")) { carry += trimmed.slice(0, -1) + " "; continue; }
    lines.push(carry + raw);
    carry = "";
  }
  if (carry) lines.push(carry);
  for (let line of lines) {
    const hash = line.search(/(^|\s)#/);
    if (hash >= 0) line = line.slice(0, hash);
    line = line.trim();
    if (line === "" || line[0] === "-") continue;
    const m = /^([A-Za-z0-9][A-Za-z0-9._-]*)\s*(\[[^\]]*\])?\s*==\s*([0-9]+(?:\.[0-9]+)*)(?=\s|;|$)/.exec(line);
    if (!m) continue;
    pins.set(m[1].replace(/[-_.]+/g, "-").toLowerCase(), m[3]);
  }
  return pins;
}

function compareVersions(a, b) {
  const x = a.split(".").map(Number);
  const y = b.split(".").map(Number);
  const n = Math.max(x.length, y.length);
  for (let i = 0; i < n; i++) {
    const p = x[i] || 0;
    const q = y[i] || 0;
    if (p !== q) return p < q ? -1 : 1;
  }
  return 0;
}

function diffLocks(oldText, newText) {
  const oldPins = parseLock(oldText);
  const newPins = parseLock(newText);
  const names = [...new Set([...oldPins.keys(), ...newPins.keys()])].sort();
  const out = [];
  for (const name of names) {
    if (!oldPins.has(name)) out.push(`added ${name} ${newPins.get(name)}`);
    else if (!newPins.has(name)) out.push(`removed ${name} ${oldPins.get(name)}`);
    else {
      const c = compareVersions(newPins.get(name), oldPins.get(name));
      if (c > 0) out.push(`upgraded ${name} ${oldPins.get(name)} -> ${newPins.get(name)}`);
      else if (c < 0) out.push(`downgraded ${name} ${oldPins.get(name)} -> ${newPins.get(name)}`);
    }
  }
  return out;
}
