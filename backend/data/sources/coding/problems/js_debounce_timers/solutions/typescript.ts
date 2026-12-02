interface DebounceOptions { leading?: boolean; trailing?: boolean; maxWait?: number }
interface Timers {
  setTimeout(cb: () => void, ms: number): number;
  clearTimeout(id: number): void;
  now(): number;
}

// independent approach: deadlines instead of two timers; one timer is re-armed for the
// earliest deadline and the callback decides what happened using timers.now()
function debounce<F extends (...args: any[]) => any>(fn: F, wait: number, options: DebounceOptions = {}, timers: Timers): any {
  const leading = options.leading ?? false;
  const trailing = options.trailing ?? true;
  const maxWait = options.maxWait;
  let waitDeadline: number | null = null;
  let maxDeadline: number | null = null;
  let timerId: number | null = null;
  let saved: { self: unknown; args: unknown[] } | null = null;
  let last: ReturnType<F> | undefined = undefined;

  const call = (c: { self: unknown; args: unknown[] }) => {
    saved = null;
    maxDeadline = null;
    last = fn.apply(c.self, c.args);
  };

  const arm = () => {
    if (timerId !== null) timers.clearTimeout(timerId);
    timerId = null;
    const candidates = [waitDeadline, maxDeadline].filter((d): d is number => d !== null);
    if (candidates.length === 0) return;
    const target = Math.min(...candidates);
    timerId = timers.setTimeout(tick, target - timers.now());
  };

  function tick(): void {
    timerId = null;
    const t = timers.now();
    if (maxDeadline !== null && t >= maxDeadline) {
      maxDeadline = null;
      if (saved) call(saved);
    }
    if (waitDeadline !== null && t >= waitDeadline) {
      waitDeadline = null;
      maxDeadline = null;
      const c = saved;
      saved = null;
      if (c && trailing) call(c);
    }
    arm();
  }

  const debounced: any = function (this: unknown, ...args: unknown[]) {
    const entry = { self: this, args };
    const t = timers.now();
    if (waitDeadline === null && leading) call(entry);
    else saved = entry;
    waitDeadline = t + wait;
    if (maxWait !== undefined && saved !== null && maxDeadline === null) maxDeadline = t + maxWait;
    arm();
    return last;
  };
  debounced.cancel = () => {
    waitDeadline = null;
    maxDeadline = null;
    saved = null;
    arm();
  };
  debounced.flush = () => {
    if (saved) call(saved);
    debounced.cancel();
    return last;
  };
  debounced.pending = () => waitDeadline !== null;
  return debounced;
}
