function processQueue(maxDeliveries, messages) {
  const q = messages.map(([id, enq, ttl, outs]) => ({ id, enq: Number(enq), ttl: Number(ttl), outs: outs.split(','), n: 0 }));
  const out = [], dlq = [];
  let t = 0;
  for (let head = 0; head < q.length; head++, t++) {
    const m = q[head];
    if (m.ttl > 0 && t >= m.enq + m.ttl) { out.push(`t=${t} ${m.id} dlq:expired`); dlq.push(m.id); continue; }
    m.n++;
    const r = m.outs[Math.min(m.n, m.outs.length) - 1];
    if (r === 'ok') out.push(`t=${t} ${m.id} ok`);
    else if (r === 'fatal') { out.push(`t=${t} ${m.id} dlq:fatal`); dlq.push(m.id); }
    else if (m.n >= maxDeliveries) { out.push(`t=${t} ${m.id} dlq:max_deliveries`); dlq.push(m.id); }
    else { out.push(`t=${t} ${m.id} retry`); q.push(m); }
  }
  out.push('dlq=' + (dlq.length ? dlq.join(',') : '-'));
  return out;
}
