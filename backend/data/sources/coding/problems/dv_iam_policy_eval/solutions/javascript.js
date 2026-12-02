function evaluateIam(identity, boundary, scps, requests) {
  // Wildcard match with "*" (any run) and "?" (one char) using greedy backtracking.
  const wild = (pattern, text, fold) => {
    const p = fold ? pattern.toLowerCase() : pattern;
    const s = fold ? text.toLowerCase() : text;
    let i = 0, j = 0, star = -1, mark = 0;
    while (j < s.length) {
      if (i < p.length && (p[i] === "?" || (p[i] === s[j] && p[i] !== "*"))) { i++; j++; }
      else if (i < p.length && p[i] === "*") { star = i++; mark = j; }
      else if (star >= 0) { i = star + 1; j = ++mark; }
      else return false;
    }
    while (i < p.length && p[i] === "*") i++;
    return i === p.length;
  };
  const list = (v) => (Array.isArray(v) ? v : [v]);
  const ipNum = (a) => a.split(".").reduce((n, o) => n * 256 + Number(o), 0);
  const inCidr = (ip, cidr) => {
    const [net, len] = cidr.split("/");
    const size = 2 ** (32 - (len === undefined ? 32 : Number(len)));
    return Math.floor(ipNum(ip) / size) === Math.floor(ipNum(net) / size);
  };
  const ops = {
    StringEquals: (h, w) => h === w,
    StringLike: (h, w) => wild(w, h, false),
    IpAddress: (h, w) => inCidr(h, w),
    Bool: (h, w) => h.toLowerCase() === w.toLowerCase(),
    NumericLessThan: (h, w) => Number(h) < Number(w),
    NumericGreaterThanEquals: (h, w) => Number(h) >= Number(w),
  };
  const negations = { StringNotEquals: "StringEquals", StringNotLike: "StringLike", NotIpAddress: "IpAddress" };
  const condOk = (cond, ctx) => Object.entries(cond || {}).every(([op, block]) =>
    Object.entries(block).every(([key, want]) => {
      const has = Object.prototype.hasOwnProperty.call(ctx, key);
      if (op in negations) return !has || !list(want).some((w) => ops[negations[op]](ctx[key], w));
      return has && list(want).some((w) => ops[op](ctx[key], w));
    }));
  const stmtMatches = (st, req) => {
    const actHit = (field) => list(st[field]).some((a) => wild(a, req.action, true));
    const resHit = (field) => list(st[field]).some((r) => wild(r, req.resource, false));
    const actionOk = st.Action !== undefined ? actHit("Action") : !actHit("NotAction");
    const resourceOk = st.Resource !== undefined ? resHit("Resource") : !resHit("NotResource");
    return actionOk && resourceOk && condOk(st.Condition, req.context || {});
  };
  const found = (docs, effect, req) => docs.some((d) => d.Statement.some((st) => st.Effect === effect && stmtMatches(st, req)));
  const bounds = boundary ? [boundary] : [];
  return requests.map((req) => {
    if (found([...identity, ...bounds, ...scps], "Deny", req)) return "DENY explicit";
    if (scps.length > 0 && !found(scps, "Allow", req)) return "DENY scp";
    if (bounds.length > 0 && !found(bounds, "Allow", req)) return "DENY boundary";
    return found(identity, "Allow", req) ? "ALLOW" : "DENY implicit";
  });
}
