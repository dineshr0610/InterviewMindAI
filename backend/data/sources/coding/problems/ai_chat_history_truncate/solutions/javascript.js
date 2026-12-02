function truncateHistory(roles, contents, budget, overhead) {
  const cost = contents.map((c) => c.split(/[ \t\n]+/).filter((t) => t.length > 0).length + overhead);
  const system = [], others = [];
  roles.forEach((r, i) => (r === "system" ? system : others).push(i));
  let total = system.reduce((s, i) => s + cost[i], 0);
  const kept = [];
  if (others.length) { const last = others[others.length - 1]; total += cost[last]; kept.push(last); }
  if (total > budget) return [];
  for (let k = others.length - 2; k >= 0; k--) {
    const i = others[k];
    if (total + cost[i] > budget) break;
    total += cost[i];
    kept.push(i);
  }
  kept.reverse();
  while (kept.length > 1 && roles[kept[0]] === "tool") kept.shift();
  return system.concat(kept).sort((a, b) => a - b);
}
