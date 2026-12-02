class DomEvent {
  constructor(type, { bubbles = false, cancelable = false } = {}) {
    this.type = type;
    this.bubbles = bubbles;
    this.cancelable = cancelable;
    this.target = null;
    this.currentTarget = null;
    this.eventPhase = 0;
    this.defaultPrevented = false;
    this._stop = false;
    this._stopNow = false;
    this._passive = false;
    this._dispatching = false;
  }
  stopPropagation() { this._stop = true; }
  stopImmediatePropagation() { this._stop = true; this._stopNow = true; }
  preventDefault() { if (this.cancelable && !this._passive) this.defaultPrevented = true; }
}

class DomNode {
  constructor(name) {
    this.name = name;
    this.parent = null;
    this._listeners = [];
  }

  appendChild(child) {
    child.parent = this;
    return child;
  }

  static _norm(options) {
    if (typeof options === "boolean") return { capture: options, once: false, passive: false };
    const o = options || {};
    return { capture: !!o.capture, once: !!o.once, passive: !!o.passive };
  }

  addEventListener(type, listener, options) {
    if (!listener) return;
    const o = DomNode._norm(options);
    if (this._listeners.some((r) => !r.removed && r.type === type && r.listener === listener && r.capture === o.capture)) return;
    this._listeners.push({ type, listener, ...o, removed: false });
  }

  removeEventListener(type, listener, options) {
    const { capture } = DomNode._norm(options);
    const i = this._listeners.findIndex((r) => !r.removed && r.type === type && r.listener === listener && r.capture === capture);
    if (i >= 0) {
      this._listeners[i].removed = true;
      this._listeners.splice(i, 1);
    }
  }

  _invoke(event, phase, wantCapture) {
    const snapshot = this._listeners.filter((r) => r.type === event.type && (wantCapture === null || r.capture === wantCapture));
    event.currentTarget = this;
    event.eventPhase = phase;
    for (const r of snapshot) {
      if (r.removed) continue;
      if (r.once) this.removeEventListener(r.type, r.listener, r.capture);
      event._passive = r.passive;
      try {
        if (typeof r.listener === "function") r.listener.call(this, event);
        else r.listener.handleEvent(event);
      } catch (e) {
        // reported, dispatch continues
      }
      event._passive = false;
      if (event._stopNow) break;
    }
  }

  dispatchEvent(event) {
    if (event._dispatching) throw new Error("InvalidStateError");
    event._dispatching = true;
    event._stop = false;
    event._stopNow = false;
    event.target = this;
    const ancestors = [];
    for (let p = this.parent; p; p = p.parent) ancestors.push(p);
    try {
      for (let i = ancestors.length - 1; i >= 0 && !event._stop; i--) ancestors[i]._invoke(event, 1, true);
      if (!event._stop) this._invoke(event, 2, true);
      if (!event._stop) this._invoke(event, 2, false);
      if (event.bubbles) for (let i = 0; i < ancestors.length && !event._stop; i++) ancestors[i]._invoke(event, 3, false);
    } finally {
      event.currentTarget = null;
      event.eventPhase = 0;
      event._dispatching = false;
    }
    return !event.defaultPrevented;
  }
}
