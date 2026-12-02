function hpaReplicas(current, minReplicas, maxReplicas, targetPercent, requestMillicores, usages, window) {
  // BigInt keeps the products exact for large inputs.
  const B = BigInt;
  const recs = [];
  const result = [];
  let replicas = current;
  const clamp = (x) => Math.min(Math.max(x, minReplicas), maxReplicas);
  for (const u of usages) {
    let rec;
    if (replicas < minReplicas || replicas > maxReplicas) rec = clamp(replicas);
    else if (u < 0) rec = replicas;
    else {
      const desiredTotal = B(targetPercent) * B(replicas) * B(requestMillicores);
      const used = B(u) * 100n;
      const diff = used > desiredTotal ? used - desiredTotal : desiredTotal - used;
      if (diff * 10n <= desiredTotal) rec = replicas;
      else {
        const per = B(targetPercent) * B(requestMillicores);
        rec = clamp(Number((used + per - 1n) / per));
      }
    }
    recs.push(rec);
    if (rec > replicas) {
      replicas = Math.min(rec, Math.max(replicas * 2, replicas + 4));
    } else if (rec < replicas) {
      const recent = recs.slice(Math.max(0, recs.length - window));
      replicas = Math.min(replicas, Math.max(...recent));
    }
    result.push(replicas);
  }
  return result;
}
