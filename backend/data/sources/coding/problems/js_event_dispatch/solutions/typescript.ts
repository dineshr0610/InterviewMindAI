type ListenerFn = (this: DomNode, event: DomEvent) => void;
type Listener = ListenerFn | { handleEvent(event: DomEvent): void };
type ListenerOptions = boolean | { capture?: boolean; once?: boolean; passive?: boolean };
type Entry = { listener: Listener; capture: boolean; once: boolean; passive: boolean; alive: boolean };

// independent approach: listeners grouped per type in a Map, dispatch state kept in a WeakMap
// outside the event object, and the whole path processed as a list of (node, phase, filter) steps
const eventState = new WeakMap<DomEvent, { stop: boolean; stopNow: boolean; inPassive: boolean; active: boolean }>();

class DomEvent {
  type: string;
  bubbles: boolean;
  cancelable: boolean;
  target: DomNode | null = null;
  currentTarget: DomNode | null = null;
  eventPhase = 0;
  defaultPrevented = false;

  constructor(type: string, { bubbles = false, cancelable = false }: { bubbles?: boolean; cancelable?: boolean } = {}) {
    this.type = type;
    this.bubbles = bubbles;
    this.cancelable = cancelable;
    eventState.set(this, { stop: false, stopNow: false, inPassive: false, active: false });
  }

  private get st() {
    return eventState.get(this)!;
  }

  stopPropagation(): void {
    this.st.stop = true;
  }

  stopImmediatePropagation(): void {
    this.st.stop = true;
    this.st.stopNow = true;
  }

  preventDefault(): void {
    if (!this.cancelable || this.st.inPassive) return;
    this.defaultPrevented = true;
  }
}

class DomNode {
  name: string;
  parent: DomNode | null = null;
  private byType = new Map<string, Entry[]>();

  constructor(name: string) {
    this.name = name;
  }

  appendChild(child: DomNode): DomNode {
    child.parent = this;
    return child;
  }

  addEventListener(type: string, listener: Listener, options?: ListenerOptions): void {
    if (listener == null) return;
    const capture = typeof options === "boolean" ? options : Boolean(options?.capture);
    const once = typeof options === "object" && options !== null ? Boolean(options.once) : false;
    const passive = typeof options === "object" && options !== null ? Boolean(options.passive) : false;
    const list = this.byType.get(type) ?? [];
    if (list.some((e) => e.listener === listener && e.capture === capture)) return;
    list.push({ listener, capture, once, passive, alive: true });
    this.byType.set(type, list);
  }

  removeEventListener(type: string, listener: Listener, options?: ListenerOptions): void {
    const capture = typeof options === "boolean" ? options : Boolean(options?.capture);
    const list = this.byType.get(type);
    if (!list) return;
    const keep: Entry[] = [];
    for (const e of list) {
      if (e.listener === listener && e.capture === capture) e.alive = false;
      else keep.push(e);
    }
    this.byType.set(type, keep);
  }

  dispatchEvent(event: DomEvent): boolean {
    const st = eventState.get(event)!;
    if (st.active) throw new Error("InvalidStateError");
    st.active = true;
    st.stop = false;
    st.stopNow = false;
    event.target = this;
    const chain: DomNode[] = [];
    let cur: DomNode | null = this;
    while (cur !== null) { chain.unshift(cur); cur = cur.parent; }
    const steps: Array<[DomNode, number, boolean]> = [];
    for (const n of chain.slice(0, -1)) steps.push([n, 1, true]);
    steps.push([this, 2, true], [this, 2, false]);
    if (event.bubbles) for (const n of chain.slice(0, -1).reverse()) steps.push([n, 3, false]);
    try {
      for (const [node, phase, captureOnly] of steps) {
        if (st.stop) break;
        const entries = (node.byType.get(event.type) ?? []).filter((e) => e.capture === captureOnly);
        event.currentTarget = node;
        event.eventPhase = phase;
        for (const e of entries) {
          if (!e.alive) continue;
          if (e.once) node.removeEventListener(event.type, e.listener, e.capture);
          st.inPassive = e.passive;
          try {
            if (typeof e.listener === "function") e.listener.call(node, event);
            else e.listener.handleEvent(event);
          } catch {
            // swallowed like an uncaught listener error
          } finally {
            st.inPassive = false;
          }
          if (st.stopNow) break;
        }
      }
    } finally {
      event.currentTarget = null;
      event.eventPhase = 0;
      st.active = false;
    }
    return !event.defaultPrevented;
  }
}
