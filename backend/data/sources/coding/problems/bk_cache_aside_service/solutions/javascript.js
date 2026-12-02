class CachedUserService {
  constructor(db, ttl) { this.db = db; this.ttl = ttl; this.cache = new Map(); }

  get(id, now) {
    const e = this.cache.get(id);
    if (e && now < e.at + this.ttl) return e.value;
    const value = this.db.read(id);
    const v = value === undefined ? null : value;
    this.cache.set(id, { value: v, at: now });
    return v;
  }

  update(id, value, now) {
    this.db.write(id, value);
    this.cache.set(id, { value, at: now });
  }

  delete(id, now) {
    this.db.delete(id);
    this.cache.delete(id);
  }
}
