function schedulePods(nodes, pods) {
  const used = {};
  for (const n of nodes) used[n.name] = { cpu: 0, memory: 0 };
  const matchesToleration = (tol, taint) => {
    if (tol.effect && tol.effect !== taint.effect) return false;
    if ((tol.operator || "Equal") === "Exists") return !tol.key || tol.key === taint.key;
    return tol.key === taint.key && (tol.value || "") === (taint.value || "");
  };
  const tolerated = (pod, taint) => (pod.tolerations || []).some((t) => matchesToleration(t, taint));
  return pods.map((pod) => {
    const candidates = [];
    for (const n of nodes) {
      const sel = pod.nodeSelector || {};
      const labels = n.labels || {};
      if (!Object.keys(sel).every((k) => labels[k] === sel[k])) continue;
      const taints = n.taints || [];
      if (taints.some((t) => (t.effect === "NoSchedule" || t.effect === "NoExecute") && !tolerated(pod, t))) continue;
      const cpuFree = n.cpu - used[n.name].cpu - pod.cpu;
      const memFree = n.memory - used[n.name].memory - pod.memory;
      if (cpuFree < 0 || memFree < 0) continue;
      const penalty = taints.filter((t) => t.effect === "PreferNoSchedule" && !tolerated(pod, t)).length;
      const score = Math.floor((Math.floor(cpuFree * 100 / n.cpu) + Math.floor(memFree * 100 / n.memory)) / 2);
      candidates.push({ name: n.name, penalty, score });
    }
    if (candidates.length === 0) return pod.name + " Pending";
    candidates.sort((a, b) => a.penalty - b.penalty || b.score - a.score || (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
    const pick = candidates[0].name;
    used[pick].cpu += pod.cpu;
    used[pick].memory += pod.memory;
    return pod.name + " -> " + pick;
  });
}
