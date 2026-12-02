function randomSearchConfigs(space, nTrials, seed) {
  let state = BigInt(seed);
  const MOD = 2n ** 31n;
  const draw = () => {
    state = (state * 1103515245n + 12345n) % MOD;
    return Number(state) / 2147483648;
  };
  const out = [];
  for (let t = 0; t < nTrials; t++) {
    const cfg = {};
    for (const spec of space) {
      const u = draw();
      if (spec.type === "uniform") cfg[spec.name] = spec.low + u * (spec.high - spec.low);
      else if (spec.type === "loguniform") {
        const lo = Math.log(spec.low), hi = Math.log(spec.high);
        cfg[spec.name] = Math.exp(lo + u * (hi - lo));
      } else if (spec.type === "int") cfg[spec.name] = spec.low + Math.floor(u * (spec.high - spec.low + 1));
      else cfg[spec.name] = spec.values[Math.floor(u * spec.values.length)];
    }
    out.push(cfg);
  }
  return out;
}
