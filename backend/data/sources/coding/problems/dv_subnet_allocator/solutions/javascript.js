function allocateSubnets(vpc, reserved, requests) {
  const parse = (c) => {
    const [a, l] = c.split("/");
    const n = a.split(".").reduce((acc, o) => acc * 256 + Number(o), 0);
    return [n, Number(l)];
  };
  const show = (n, l) => [Math.floor(n / 16777216) % 256, Math.floor(n / 65536) % 256, Math.floor(n / 256) % 256, n % 256].join(".") + "/" + l;
  const [lo, vlen] = parse(vpc);
  const hi = lo + 2 ** (32 - vlen);
  // Taken intervals [s, e), kept sorted by start; merged lazily when computing gaps.
  let taken = reserved.map((c) => { const [s, l] = parse(c); return [s, s + 2 ** (32 - l)]; });
  return requests.map((plen) => {
    if (plen < vlen || plen > 32) return "FAILED";
    const size = 2 ** (32 - plen);
    taken.sort((a, b) => a[0] - b[0]);
    let cursor = lo; // everything below cursor is either taken or before the VPC
    const tryGap = (gs, ge) => {
      const start = Math.ceil(gs / size) * size;
      return start + size <= ge ? start : null;
    };
    let found = null;
    for (const [s, e] of taken) {
      if (e <= cursor) continue;
      if (s > cursor) {
        found = tryGap(cursor, Math.min(s, hi));
        if (found !== null) break;
      }
      cursor = Math.max(cursor, e);
      if (cursor >= hi) break;
    }
    if (found === null && cursor < hi) found = tryGap(cursor, hi);
    if (found === null) return "FAILED";
    taken.push([found, found + size]);
    return show(found, plen);
  });
}
