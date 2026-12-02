function evaluateFirewall(policy, rules, packets) {
  const toInt = (ip) => ip.split(".").reduce((a, o) => a * 256 + Number(o), 0);
  // Network membership via integer division (no bit operators, avoids 32-bit sign issues).
  const inNet = (ipNum, spec) => {
    const negate = spec[0] === "!";
    const body = negate ? spec.slice(1) : spec;
    const [net, len] = body.split("/");
    const block = 2 ** (32 - (len === undefined ? 32 : Number(len)));
    const match = Math.floor(ipNum / block) === Math.floor(toInt(net) / block);
    return negate ? !match : match;
  };
  const table = rules.map((r) => {
    const t = r.split(/\s+/);
    const o = {};
    for (let i = 1; i + 1 < t.length; i += 2) o[t[i]] = t[i + 1];
    return { action: t[0], o };
  });
  return packets.map((line) => {
    const [proto, srcRaw, , dstRaw, state] = line.split(/\s+/);
    const [src] = srcRaw.split(":");
    const [dst, dportText] = dstRaw.split(":");
    const s = toInt(src), d = toInt(dst);
    const logs = [];
    let result = null;
    for (let i = 0; i < table.length && result === null; i++) {
      const { action, o } = table[i];
      const ok =
        (o.proto === undefined || o.proto === "all" || o.proto === proto) &&
        (o.src === undefined || inNet(s, o.src)) &&
        (o.dst === undefined || inNet(d, o.dst)) &&
        (o.dport === undefined || (dportText !== undefined && (() => {
          const [a, b] = o.dport.split(":");
          const port = Number(dportText);
          return port >= Number(a) && port <= Number(b === undefined ? a : b);
        })())) &&
        (o.state === undefined || o.state.split(",").includes(state));
      if (!ok) continue;
      if (action === "LOG") logs.push(i + 1);
      else result = `${action} by rule ${i + 1}`;
    }
    if (result === null) result = `${policy} by policy`;
    return logs.length ? `${result} (logged by ${logs.join(",")})` : result;
  });
}
