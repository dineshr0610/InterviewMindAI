function createStore(reducer, preloadedState, enhancer) {
  if (typeof preloadedState === "function" && enhancer === undefined) {
    enhancer = preloadedState;
    preloadedState = undefined;
  }
  if (enhancer !== undefined) return enhancer(createStore)(reducer, preloadedState);
  let state = preloadedState;
  let current = [];
  let next = current;
  let dispatching = false;
  const ensureCopy = () => { if (next === current) next = current.slice(); };
  const getState = () => state;
  const subscribe = (listener) => {
    let active = true;
    ensureCopy();
    next.push(listener);
    return () => {
      if (!active) return;
      active = false;
      ensureCopy();
      next.splice(next.indexOf(listener), 1);
    };
  };
  const dispatch = (action) => {
    const proto = action !== null && typeof action === "object" ? Object.getPrototypeOf(action) : undefined;
    if (proto !== Object.prototype && proto !== null) throw new Error("Actions must be plain objects");
    if (action.type === undefined) throw new Error("Actions may not have an undefined type");
    if (dispatching) throw new Error("Reducers may not dispatch actions");
    try {
      dispatching = true;
      state = reducer(state, action);
    } finally {
      dispatching = false;
    }
    const listeners = (current = next);
    for (const l of listeners) l();
    return action;
  };
  dispatch({ type: "@@INIT" });
  return { getState, dispatch, subscribe };
}

function combineReducers(reducers) {
  const keys = Object.keys(reducers);
  return (state = {}, action) => {
    let changed = Object.keys(state).length !== keys.length;
    const nextState = {};
    for (const key of keys) {
      const prev = state[key];
      const value = reducers[key](prev, action);
      if (value === undefined) throw new Error('Reducer "' + key + '" returned undefined');
      nextState[key] = value;
      if (value !== prev) changed = true;
    }
    if (!changed) for (const k of Object.keys(state)) if (!keys.includes(k)) changed = true;
    return changed ? nextState : state;
  };
}

function applyMiddleware(...middlewares) {
  return (createStoreFn) => (reducer, preloadedState) => {
    const store = createStoreFn(reducer, preloadedState);
    let dispatch = () => {
      throw new Error("Dispatching while constructing your middleware is not allowed");
    };
    const api = { getState: store.getState, dispatch: (...args) => dispatch(...args) };
    const chain = middlewares.map((m) => m(api));
    dispatch = chain.reduceRight((acc, link) => link(acc), store.dispatch);
    return { ...store, dispatch };
  };
}
