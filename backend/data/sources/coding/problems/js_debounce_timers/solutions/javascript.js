function debounce(fn, wait, options = {}, timers) {
  const { leading = false, trailing = true, maxWait } = options;
  let waitId = null, maxId = null, pending = null, result;
  const invoke = (call) => {
    pending = null;
    if (maxId !== null) { timers.clearTimeout(maxId); maxId = null; }
    result = fn.apply(call.thisArg, call.args);
  };
  const onWait = () => {
    waitId = null;
    const call = pending;
    pending = null;
    if (call && trailing) invoke(call);
    if (maxId !== null) { timers.clearTimeout(maxId); maxId = null; }
  };
  const onMax = () => {
    maxId = null;
    if (pending) invoke(pending);
  };
  const debounced = function (...args) {
    const call = { thisArg: this, args };
    const burstStart = waitId === null;
    if (burstStart && leading) invoke(call);
    else pending = call;
    if (waitId !== null) timers.clearTimeout(waitId);
    waitId = timers.setTimeout(onWait, wait);
    if (maxWait !== undefined && pending && maxId === null) maxId = timers.setTimeout(onMax, maxWait);
    return result;
  };
  debounced.cancel = () => {
    if (waitId !== null) timers.clearTimeout(waitId);
    if (maxId !== null) timers.clearTimeout(maxId);
    waitId = maxId = null;
    pending = null;
  };
  debounced.flush = () => {
    if (pending) invoke(pending);
    debounced.cancel();
    return result;
  };
  debounced.pending = () => waitId !== null;
  return debounced;
}
