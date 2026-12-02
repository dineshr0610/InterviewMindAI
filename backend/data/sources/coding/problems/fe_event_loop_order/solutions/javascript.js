function eventLoopLog(script) {
  const out = [];
  const micro = [];
  let microHead = 0;
  const timers = [];
  let now = 0, seq = 0;
  const run = (body) => {
    for (const op of body) {
      if (op.op === "log") out.push(op.msg);
      else if (op.op === "micro") micro.push(op.body);
      else if (op.op === "timeout") timers.push({ due: now + op.delay, seq: seq++, body: op.body });
    }
  };
  const drain = () => { while (microHead < micro.length) run(micro[microHead++]); };
  run(script);
  drain();
  while (timers.length > 0) {
    let best = 0;
    for (let i = 1; i < timers.length; i++) {
      const t = timers[i], b = timers[best];
      if (t.due < b.due || (t.due === b.due && t.seq < b.seq)) best = i;
    }
    const [timer] = timers.splice(best, 1);
    now = timer.due;
    run(timer.body);
    drain();
  }
  return out;
}
