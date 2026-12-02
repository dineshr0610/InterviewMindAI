type VNode = string | { type: string; key?: string; props?: Record<string, unknown>; children?: VNode[] };

// independent approach: explicit work stack (pre-order) and an O(k^2) DP for the LIS
function diffTrees(oldTree: VNode, newTree: VNode): string[] {
  const patches: string[] = [];
  const join = (p: string, i: number) => `${p === "/" ? "" : p}/${i}`;
  const longestIncreasing = (xs: number[]): number => {
    const best = xs.map(() => 1);
    let max = 0;
    for (let i = 0; i < xs.length; i++) {
      for (let j = 0; j < i; j++) if (xs[j] < xs[i] && best[j] + 1 > best[i]) best[i] = best[j] + 1;
      if (best[i] > max) max = best[i];
    }
    return max;
  };
  const work: Array<[VNode, VNode, string]> = [[oldTree, newTree, "/"]];
  while (work.length > 0) {
    const [a, b, path] = work.pop()!;
    if (typeof a === "string" || typeof b === "string") {
      if (typeof a === "string" && typeof b === "string") {
        if (a !== b) patches.push(`TEXT ${path} ${JSON.stringify(b)}`);
      } else patches.push(`REPLACE ${path}`);
      continue;
    }
    if (a.type !== b.type || a.key !== b.key) {
      patches.push(`REPLACE ${path}`);
      continue;
    }
    const oldProps = a.props ?? {};
    const newProps = b.props ?? {};
    const propNames = Array.from(new Set(Object.keys(oldProps).concat(Object.keys(newProps)))).sort();
    for (const name of propNames) {
      if (!Object.prototype.hasOwnProperty.call(newProps, name)) patches.push(`UNSET ${path} ${name}`);
      else if (JSON.stringify(oldProps[name]) !== JSON.stringify(newProps[name])) patches.push(`SET ${path} ${name}=${JSON.stringify(newProps[name])}`);
    }
    const oldKids = a.children ?? [];
    const newKids = b.children ?? [];
    const hasKey = (n: VNode) => typeof n !== "string" && n.key !== undefined;
    const pairs: Array<[VNode, VNode, string]> = [];
    if (oldKids.length + newKids.length > 0 && oldKids.every(hasKey) && newKids.every(hasKey)) {
      const keyOf = (n: VNode) => (n as { key: string }).key;
      const oldPos = new Map<string, number>();
      oldKids.forEach((n, i) => oldPos.set(keyOf(n), i));
      const newSet = new Set(newKids.map(keyOf));
      oldKids.filter((n) => !newSet.has(keyOf(n))).forEach((n) => patches.push(`REMOVE ${path} key=${keyOf(n)}`));
      const positions: number[] = [];
      newKids.forEach((n, i) => {
        const at = oldPos.get(keyOf(n));
        if (at === undefined) patches.push(`INSERT ${path} key=${keyOf(n)} at ${i}`);
        else {
          positions.push(at);
          pairs.push([oldKids[at], n, join(path, i)]);
        }
      });
      const moves = positions.length - longestIncreasing(positions);
      if (moves > 0) patches.push(`MOVES ${path} ${moves}`);
    } else {
      for (let i = oldKids.length - 1; i >= newKids.length; i--) patches.push(`REMOVE ${join(path, i)}`);
      for (let i = oldKids.length; i < newKids.length; i++) patches.push(`INSERT ${join(path, i)}`);
      const common = Math.min(oldKids.length, newKids.length);
      for (let i = 0; i < common; i++) pairs.push([oldKids[i], newKids[i], join(path, i)]);
    }
    for (let i = pairs.length - 1; i >= 0; i--) work.push(pairs[i]);
  }
  return patches;
}
