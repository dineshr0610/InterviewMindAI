type Action = { type: unknown; [key: string]: unknown };
type Reducer<S = any> = (state: S | undefined, action: Action) => S;
type Listener = () => void;
interface Store<S = any> {
  getState(): S;
  dispatch(action: any): any;
  subscribe(listener: Listener): () => void;
}
type StoreCreator = (reducer: Reducer, preloadedState?: any) => Store;
type Enhancer = (createStore: StoreCreator) => StoreCreator;
type MiddlewareAPI = { getState(): any; dispatch(action: any): any };
type Middleware = (api: MiddlewareAPI) => (next: (action: any) => any) => (action: any) => any;

// independent approach: listeners in a Map keyed by subscription id (snapshot = Array.from at
// dispatch time), class-free closures, and an explicit compose helper
function compose(...fns: Array<(x: any) => any>): (x: any) => any {
  return (x) => {
    let acc = x;
    for (let i = fns.length - 1; i >= 0; i--) acc = fns[i](acc);
    return acc;
  };
}

function isPlainObject(x: unknown): boolean {
  if (typeof x !== "object" || x === null) return false;
  const proto = Object.getPrototypeOf(x);
  return proto === null || proto === Object.prototype;
}

function createStore(reducer: Reducer, preloadedState?: any, enhancer?: Enhancer): Store {
  if (enhancer === undefined && typeof preloadedState === "function") {
    return (preloadedState as Enhancer)(createStore)(reducer, undefined);
  }
  if (typeof enhancer === "function") return enhancer(createStore)(reducer, preloadedState);
  let current: any = preloadedState;
  let inReducer = false;
  let nextId = 0;
  const subs = new Map<number, Listener>();
  const store: Store = {
    getState: () => current,
    subscribe(listener: Listener) {
      const id = nextId++;
      subs.set(id, listener);
      return () => { subs.delete(id); };
    },
    dispatch(action: any) {
      if (!isPlainObject(action)) throw new Error("Actions must be plain objects");
      if (typeof action.type === "undefined") throw new Error("Actions may not have an undefined type");
      if (inReducer) throw new Error("Reducers may not dispatch actions");
      inReducer = true;
      try {
        current = reducer(current, action);
      } finally {
        inReducer = false;
      }
      Array.from(subs.values()).forEach((l) => l());
      return action;
    },
  };
  store.dispatch({ type: "@@INIT" });
  return store;
}

function combineReducers(reducers: Record<string, Reducer>): Reducer<Record<string, any>> {
  const entries = Object.entries(reducers);
  return (state = {}, action) => {
    const result: Record<string, any> = {};
    let same = true;
    for (const [key, slice] of entries) {
      const before = state[key];
      const after = slice(before, action);
      if (typeof after === "undefined") throw new Error(`Reducer "${key}" returned undefined`);
      result[key] = after;
      same = same && after === before;
    }
    const stateKeys = Object.keys(state);
    same = same && stateKeys.length === entries.length && stateKeys.every((k) => k in reducers);
    return same ? state : result;
  };
}

function applyMiddleware(...middlewares: Middleware[]): Enhancer {
  return (create) => (reducer, preloadedState) => {
    const base = create(reducer, preloadedState);
    let ready = false;
    let composed: (action: any) => any = base.dispatch;
    const api: MiddlewareAPI = {
      getState: () => base.getState(),
      dispatch: (action: any) => {
        if (!ready) throw new Error("Dispatching while constructing your middleware is not allowed");
        return composed(action);
      },
    };
    const links = middlewares.map((mw) => mw(api));
    composed = compose(...links)(base.dispatch);
    ready = true;
    return { getState: base.getState, subscribe: base.subscribe, dispatch: (action: any) => composed(action) };
  };
}
