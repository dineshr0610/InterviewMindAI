function undoable(reducer, options = {}) {
  const { limit, filter, groupBy } = options;
  let lastGroup = null;
  return function (state, action) {
    if (state === undefined) {
      lastGroup = null;
      return { past: [], present: reducer(undefined, action), future: [] };
    }
    const { past, present, future } = state;
    switch (action.type) {
      case "UNDO":
        if (past.length === 0) return state;
        lastGroup = null;
        return { past: past.slice(0, -1), present: past[past.length - 1], future: [present, ...future] };
      case "REDO":
        if (future.length === 0) return state;
        lastGroup = null;
        return { past: [...past, present], present: future[0], future: future.slice(1) };
      case "JUMP": {
        const timeline = [...past, present, ...future];
        const i = action.index;
        if (!Number.isInteger(i) || i < 0 || i >= timeline.length) return state;
        lastGroup = null;
        return { past: timeline.slice(0, i), present: timeline[i], future: timeline.slice(i + 1) };
      }
      case "CLEAR_HISTORY":
        lastGroup = null;
        return { past: [], present, future: [] };
      default: {
        const next = reducer(present, action);
        if (next === present) return state;
        if (filter && !filter(action)) {
          lastGroup = null;
          return { past, present: next, future };
        }
        const key = groupBy ? groupBy(action) : null;
        if (key !== null && key !== undefined && key === lastGroup) return { past, present: next, future };
        lastGroup = key === undefined ? null : key;
        let newPast = [...past, present];
        if (limit !== undefined && newPast.length > limit) newPast = newPast.slice(newPast.length - limit);
        return { past: newPast, present: next, future: [] };
      }
    }
  };
}
