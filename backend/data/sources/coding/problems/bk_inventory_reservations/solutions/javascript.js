function inventory(ops) {
  const stock = new Map();
  const holds = new Map(); // order -> Map(sku -> {qty, exp})
  const finished = new Set();
  const held = (sku, t) => { let s = 0; for (const h of holds.values()) { const x = h.get(sku); if (x && x.exp > t) s += x.qty; } return s; };
  const out = [];
  for (const op of ops) {
    const kind = op[0], t = Number(op[1]);
    if (kind === 'stock') { stock.set(op[2], (stock.get(op[2]) || 0) + Number(op[3])); out.push('ok'); }
    else if (kind === 'available') out.push(String((stock.get(op[2]) || 0) - held(op[2], t)));
    else if (kind === 'reserve') {
      const [, , order, sku, q, ttl] = op;
      const qty = Number(q);
      if (finished.has(order)) out.push('409');
      else if ((stock.get(sku) || 0) - held(sku, t) >= qty) {
        if (!holds.has(order)) holds.set(order, new Map());
        const h = holds.get(order), cur = h.get(sku);
        const base = cur && cur.exp > t ? cur.qty : 0;
        h.set(sku, { qty: base + qty, exp: t + Number(ttl) });
        out.push('reserved');
      } else out.push('insufficient');
    } else if (kind === 'confirm') {
      const order = op[2], h = holds.get(order);
      if (!h || finished.has(order)) { out.push('404'); continue; }
      holds.delete(order); finished.add(order);
      if ([...h.values()].some((x) => x.exp <= t)) { out.push('expired'); continue; }
      for (const [sku, x] of h) stock.set(sku, stock.get(sku) - x.qty);
      out.push('confirmed');
    } else {
      const order = op[2], h = holds.get(order);
      if (!h || finished.has(order) || ![...h.values()].some((x) => x.exp > t)) { out.push('404'); continue; }
      holds.delete(order); finished.add(order); out.push('released');
    }
  }
  return out;
}
