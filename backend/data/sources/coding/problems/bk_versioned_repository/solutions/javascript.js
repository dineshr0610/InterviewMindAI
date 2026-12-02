class NotFoundError extends Error {}

class VersionConflictError extends Error {
  constructor(current) { super(`version conflict, current=${current}`); this.current = current; }
}

class Repository {
  constructor() { this.rows = new Map(); this.nextId = 1; }

  create(data) {
    const rec = { id: this.nextId++, version: 1, data };
    this.rows.set(rec.id, rec);
    return { ...rec };
  }

  get(id) {
    const rec = this.rows.get(id);
    if (!rec) throw new NotFoundError(String(id));
    return { ...rec };
  }

  check(id, expectedVersion) {
    const rec = this.rows.get(id);
    if (!rec) throw new NotFoundError(String(id));
    if (rec.version !== expectedVersion) throw new VersionConflictError(rec.version);
    return rec;
  }

  update(id, expectedVersion, data) {
    const cur = this.check(id, expectedVersion);
    const next = { id, version: cur.version + 1, data };
    this.rows.set(id, next);
    return { ...next };
  }

  delete(id, expectedVersion) {
    this.check(id, expectedVersion);
    this.rows.delete(id);
  }

  listAll() {
    return [...this.rows.values()].sort((a, b) => a.id - b.id).map((r) => ({ ...r }));
  }
}
