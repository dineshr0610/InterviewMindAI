function runSaga(actionRetries, compAttempts, steps) {
  const log = [], stack = [];
  const pick = (list, i) => list[Math.min(i, list.length - 1)];
  let aborted = false;
  for (const s of steps) {
    const [name, a, c] = s.split('|');
    const acts = a.split(','), comps = c.split(',');
    let r;
    for (let i = 0; i <= actionRetries; i++) {
      r = pick(acts, i);
      log.push(`do ${name} ${r}`);
      if (r !== 'timeout') break;
    }
    if (r === 'ok') { stack.push([name, comps]); continue; }
    if (r === 'timeout') stack.push([name, comps]);
    aborted = true;
    break;
  }
  if (!aborted) return [...log, 'completed'];
  let manual = false;
  while (stack.length) {
    const [name, comps] = stack.pop();
    let ok = false;
    for (let i = 0; i < compAttempts && !ok; i++) {
      const r = pick(comps, i);
      log.push(`undo ${name} ${r}`);
      ok = r === 'ok';
    }
    if (!ok) { log.push(`manual ${name}`); manual = true; }
  }
  return [...log, manual ? 'failed' : 'compensated'];
}
