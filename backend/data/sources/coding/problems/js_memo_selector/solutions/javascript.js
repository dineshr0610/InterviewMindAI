function createSelector(...funcs) {
  const resultFn = funcs.pop();
  const inputs = funcs.length === 1 && Array.isArray(funcs[0]) ? funcs[0] : funcs;
  let lastInputs = null;
  let lastResult;
  let count = 0;
  const selector = (...args) => {
    const values = inputs.map((f) => f(...args));
    if (lastInputs !== null && values.length === lastInputs.length && values.every((v, i) => v === lastInputs[i])) return lastResult;
    lastInputs = values;
    lastResult = resultFn(...values);
    count++;
    return lastResult;
  };
  selector.recomputations = () => count;
  selector.resetRecomputations = () => { count = 0; };
  return selector;
}
