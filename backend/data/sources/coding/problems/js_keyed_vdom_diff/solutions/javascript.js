function diffTrees(oldTree, newTree) {
  const out = [];
  const isText = (n) => typeof n === "string";
  const childPath = (path, i) => (path === "/" ? "/" + i : path + "/" + i);
  const lisLength = (seq) => {
    const tops = [];
    for (const x of seq) {
      let lo = 0, hi = tops.length;
      while (lo < hi) {
        const mid = (lo + hi) >> 1;
        if (tops[mid] < x) lo = mid + 1;
        else hi = mid;
      }
      tops[lo] = x;
    }
    return tops.length;
  };
  const diff = (a, b, path) => {
    if (isText(a) && isText(b)) {
      if (a !== b) out.push("TEXT " + path + " " + JSON.stringify(b));
      return;
    }
    if (isText(a) || isText(b) || a.type !== b.type || a.key !== b.key) {
      out.push("REPLACE " + path);
      return;
    }
    const pa = a.props || {}, pb = b.props || {};
    const names = [...new Set([...Object.keys(pa), ...Object.keys(pb)])].sort();
    for (const n of names) {
      if (!(n in pb)) out.push("UNSET " + path + " " + n);
      else if (JSON.stringify(pa[n]) !== JSON.stringify(pb[n])) out.push("SET " + path + " " + n + "=" + JSON.stringify(pb[n]));
    }
    const A = a.children || [], B = b.children || [];
    const all = [...A, ...B];
    const keyedMode = all.length > 0 && all.every((c) => !isText(c) && c.key !== undefined);
    if (!keyedMode) {
      for (let i = A.length - 1; i >= B.length; i--) out.push("REMOVE " + childPath(path, i));
      for (let i = A.length; i < B.length; i++) out.push("INSERT " + childPath(path, i));
      for (let i = 0; i < Math.min(A.length, B.length); i++) diff(A[i], B[i], childPath(path, i));
      return;
    }
    const oldIndex = new Map(A.map((c, i) => [c.key, i]));
    const newKeys = new Set(B.map((c) => c.key));
    for (const c of A) if (!newKeys.has(c.key)) out.push("REMOVE " + path + " key=" + c.key);
    const kept = [];
    B.forEach((c, i) => {
      if (oldIndex.has(c.key)) kept.push([oldIndex.get(c.key), i]);
      else out.push("INSERT " + path + " key=" + c.key + " at " + i);
    });
    const moves = kept.length - lisLength(kept.map(([o]) => o));
    if (moves > 0) out.push("MOVES " + path + " " + moves);
    for (const [o, i] of kept) diff(A[o], B[i], childPath(path, i));
  };
  diff(oldTree, newTree, "/");
  return out;
}
