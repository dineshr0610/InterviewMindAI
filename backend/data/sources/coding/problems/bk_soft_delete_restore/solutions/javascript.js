function userStore(retention, ops) {
  const users = new Map();
  const activeEmail = new Map(); // lower email -> id
  const out = [];
  for (const op of ops) {
    const t = BigInt(op[1]);
    for (const [id, u] of [...users]) {
      if (u.deletedAt !== null && t >= u.deletedAt + BigInt(retention)) users.delete(id);
    }
    const kind = op[0];
    if (kind === 'create') {
      const [, , id, email] = op;
      if (users.has(id)) out.push('409 id exists');
      else if (activeEmail.has(email.toLowerCase())) out.push('409 email taken');
      else { users.set(id, { email, deletedAt: null }); activeEmail.set(email.toLowerCase(), id); out.push('201'); }
    } else if (kind === 'get') {
      const u = users.get(op[2]);
      out.push(u && u.deletedAt === null ? u.email : '404');
    } else if (kind === 'delete') {
      const u = users.get(op[2]);
      if (u && u.deletedAt === null) { u.deletedAt = t; activeEmail.delete(u.email.toLowerCase()); out.push('204'); }
      else out.push('404');
    } else if (kind === 'restore') {
      const u = users.get(op[2]);
      if (!u || u.deletedAt === null) out.push('404');
      else if (activeEmail.has(u.email.toLowerCase())) out.push('409 email taken');
      else { u.deletedAt = null; activeEmail.set(u.email.toLowerCase(), op[2]); out.push('200'); }
    } else {
      const ids = [...users].filter(([, u]) => u.deletedAt === null).map(([id]) => id);
      ids.sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
      out.push(ids.join(','));
    }
  }
  return out;
}
