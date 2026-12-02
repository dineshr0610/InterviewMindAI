class Emitter {
  #map = new Map();

  #add(event, fn, once) {
    if (!this.#map.has(event)) this.#map.set(event, []);
    const rec = { fn, once, active: true };
    this.#map.get(event).push(rec);
    return () => this.#remove(event, rec);
  }

  #remove(event, rec) {
    const list = this.#map.get(event);
    rec.active = false;
    if (!list) return;
    const i = list.indexOf(rec);
    if (i >= 0) list.splice(i, 1);
  }

  on(event, listener) { return this.#add(event, listener, false); }

  once(event, listener) { return this.#add(event, listener, true); }

  off(event, listener) {
    const list = this.#map.get(event) || [];
    const rec = list.find((r) => r.fn === listener);
    if (rec) this.#remove(event, rec);
  }

  emit(event, ...args) {
    const list = this.#map.get(event);
    if (!list || list.length === 0) return false;
    let firstError = null;
    for (const rec of list.slice()) {
      if (!rec.active) continue;
      if (rec.once) this.#remove(event, rec);
      try {
        rec.fn(...args);
      } catch (e) {
        if (firstError === null) firstError = e;
      }
    }
    if (firstError !== null) throw firstError;
    return true;
  }

  listenerCount(event) {
    return (this.#map.get(event) || []).length;
  }
}
