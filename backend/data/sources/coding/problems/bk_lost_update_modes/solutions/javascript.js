function simulateUpdates(mode, initial, schedule) {
  let bal = initial, version = 0, holder = null;
  const tx = new Map(), deferred = new Map(), waiters = [], out = [];
  const exec = (name, step) => {
    if (!tx.has(name)) tx.set(name, {});
    const st = tx.get(name);
    const [op, arg] = step.split(' ');
    if (op === 'read') { st.read = bal; st.ver = version; out.push(`${name} read ${bal}`); return; }
    if (op === 'write') {
      const v = st.read + Number(arg);
      if (mode === 'optimistic') st.buf = v; else bal = v;
      out.push(`${name} write ${v}`);
      return;
    }
    if (mode === 'optimistic') {
      if (st.ver !== version) { out.push(`${name} abort`); return; }
      bal = st.buf; version++;
    }
    out.push(`${name} commit`);
    if (mode === 'pessimistic') {
      holder = null;
      // hand the lock to waiters until one of them keeps it
      while (holder === null && waiters.length) {
        const next = waiters.shift();
        holder = next;
        const steps = deferred.get(next);
        deferred.delete(next);
        for (const s of steps) exec(next, s);
      }
    }
  };
  for (const item of schedule) {
    const sp = item.indexOf(' ');
    const name = item.slice(0, sp), step = item.slice(sp + 1);
    if (mode === 'pessimistic') {
      if (deferred.has(name)) { deferred.get(name).push(step); continue; }
      if (step === 'read') {
        if (holder !== null && holder !== name) { deferred.set(name, [step]); waiters.push(name); out.push(`${name} wait`); continue; }
        holder = name;
      }
    }
    exec(name, step);
  }
  out.push(`balance=${bal}`);
  return out;
}
