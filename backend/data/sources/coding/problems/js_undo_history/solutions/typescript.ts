interface History<S> {
  past: S[];
  present: S;
  future: S[];
}
interface UndoOptions {
  limit?: number;
  filter?: (action: any) => boolean;
  groupBy?: (action: any) => unknown;
}

// independent approach: the group key travels inside the wrapper state (non-enumerable),
// and history is handled through a single timeline + cursor representation
function undoable<S>(reducer: (state: S | undefined, action: any) => S, options: UndoOptions = {}) {
  const GROUP = Symbol("group");
  type Tracked = History<S> & { [GROUP]?: unknown };
  const make = (timeline: S[], cursor: number, group: unknown = null): Tracked => {
    const h: Tracked = { past: timeline.slice(0, cursor), present: timeline[cursor], future: timeline.slice(cursor + 1) };
    Object.defineProperty(h, GROUP, { value: group, enumerable: false });
    return h;
  };
  return function (state: Tracked | undefined, action: any): History<S> {
    if (state === undefined) return make([reducer(undefined, action)], 0);
    const timeline = [...state.past, state.present, ...state.future];
    const cursor = state.past.length;
    if (action.type === "UNDO") return cursor === 0 ? state : make(timeline, cursor - 1);
    if (action.type === "REDO") return cursor === timeline.length - 1 ? state : make(timeline, cursor + 1);
    if (action.type === "JUMP") {
      const idx = action.index;
      return typeof idx === "number" && Number.isInteger(idx) && idx >= 0 && idx < timeline.length ? make(timeline, idx) : state;
    }
    if (action.type === "CLEAR_HISTORY") return make([state.present], 0);
    const updated = reducer(state.present, action);
    if (updated === state.present) return state;
    const replaceOnly = (group: unknown) => {
      const copy = timeline.slice();
      copy[cursor] = updated;
      return make(copy, cursor, group);
    };
    if (options.filter !== undefined && options.filter(action) === false) return replaceOnly(null);
    const raw = options.groupBy === undefined ? null : options.groupBy(action);
    const key = raw === undefined ? null : raw;
    const previousKey = state[GROUP] === undefined ? null : state[GROUP];
    if (key !== null && key === previousKey) return replaceOnly(key);
    let kept = timeline.slice(0, cursor + 1);
    kept.push(updated);
    const maxPast = options.limit;
    if (maxPast !== undefined && kept.length - 1 > maxPast) kept = kept.slice(kept.length - 1 - maxPast);
    return make(kept, kept.length - 1, key);
  };
}
