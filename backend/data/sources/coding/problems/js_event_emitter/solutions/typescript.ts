type Listener = (...args: any[]) => void;

// independent approach: registrations get increasing ids; removal marks ids dead in a Set
class Emitter {
  private nextId = 0;
  private regs: Record<string, Array<{ id: number; fn: Listener; once: boolean }>> = Object.create(null);
  private dead = new Set<number>();

  private add(event: string, fn: Listener, once: boolean): () => void {
    const id = this.nextId++;
    (this.regs[event] ??= []).push({ id, fn, once });
    return () => this.drop(event, id);
  }

  private drop(event: string, id: number): void {
    this.dead.add(id);
    const list = this.regs[event];
    if (list) this.regs[event] = list.filter((r) => r.id !== id);
  }

  on(event: string, listener: Listener): () => void {
    return this.add(event, listener, false);
  }

  once(event: string, listener: Listener): () => void {
    return this.add(event, listener, true);
  }

  off(event: string, listener: Listener): void {
    const list = this.regs[event] ?? [];
    for (const r of list) {
      if (r.fn === listener) {
        this.drop(event, r.id);
        return;
      }
    }
  }

  emit(event: string, ...args: unknown[]): boolean {
    const snapshot = [...(this.regs[event] ?? [])];
    if (snapshot.length === 0) return false;
    const errors: unknown[] = [];
    snapshot.forEach((r) => {
      if (this.dead.has(r.id)) return;
      if (r.once) this.drop(event, r.id);
      try {
        r.fn(...args);
      } catch (err) {
        errors.push(err);
      }
    });
    if (errors.length > 0) throw errors[0];
    return true;
  }

  listenerCount(event: string): number {
    return (this.regs[event] ?? []).length;
  }
}
