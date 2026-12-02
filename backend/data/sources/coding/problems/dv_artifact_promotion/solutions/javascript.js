function promotionGate(events, soakSeconds, freezeWindows) {
  const order = ["dev", "staging", "prod"];
  const artifacts = new Map(); // name -> {author, seq, approvers:Set}
  const current = { dev: null, staging: null, prod: null };
  const passedAt = new Map(); // "art@env" -> time
  const everInProd = new Set();
  const log = [];
  for (const line of events) {
    const f = line.split(/\s+/);
    const time = Number(f[f.length - 1]);
    switch (f[0]) {
      case "build":
        artifacts.set(f[1], { author: f[2], seq: artifacts.size, approvers: new Set() });
        break;
      case "approve": {
        const a = artifacts.get(f[1]);
        if (a && a.author !== f[2]) a.approvers.add(f[2]);
        break;
      }
      case "verify": {
        const key = f[1] + "@" + f[2];
        if (current[f[2]] !== f[1]) break;
        if (f[3] === "pass") { if (!passedAt.has(key)) passedAt.set(key, time); }
        else passedAt.delete(key);
        break;
      }
      case "rollback":
        if (everInProd.has(f[1])) { current.prod = f[1]; log.push(`ACCEPT rollback ${f[1]} prod`); }
        else log.push(`REJECT rollback ${f[1]}: never ran in prod`);
        break;
      case "deploy": {
        const [, art, env] = f;
        const a = artifacts.get(art);
        let why = "";
        if (!a) why = "unknown artifact";
        else if (env !== "dev") {
          const prev = order[order.indexOf(env) - 1];
          const key = art + "@" + prev;
          if (!passedAt.has(key)) why = "not verified in " + prev;
          else if (time - passedAt.get(key) < soakSeconds) why = "soak time not met in " + prev;
          else if (env === "prod") {
            const live = current.prod === null ? undefined : artifacts.get(current.prod);
            if (a.approvers.size < 2) why = "needs 2 approvals";
            else if (freezeWindows.some(([s, e]) => time >= s && time < e)) why = "change freeze";
            else if (live && live.seq > a.seq) why = "older than current prod";
          }
        }
        if (why) { log.push(`REJECT deploy ${art} ${env}: ${why}`); break; }
        if (current[env] !== art) passedAt.delete(art + "@" + env);
        current[env] = art;
        if (env === "prod") everInProd.add(art);
        log.push(`ACCEPT deploy ${art} ${env}`);
        break;
      }
    }
  }
  return log;
}
