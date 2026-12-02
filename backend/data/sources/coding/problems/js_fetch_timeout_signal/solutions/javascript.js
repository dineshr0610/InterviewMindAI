function fetchWithTimeout(fetchFn, url, { timeoutMs, signal }, timers) {
  return new Promise((resolve, reject) => {
    if (signal && signal.aborted) {
      reject(signal.reason);
      return;
    }
    const controller = new AbortController();
    let settled = false;
    let timerId = null;
    const onAbort = () => {
      controller.abort(signal.reason);
      finish(reject, signal.reason);
    };
    function finish(fn, value) {
      if (settled) return;
      settled = true;
      if (timerId !== null) timers.clearTimeout(timerId);
      if (signal) signal.removeEventListener("abort", onAbort);
      fn(value);
    }
    if (signal) signal.addEventListener("abort", onAbort);
    timerId = timers.setTimeout(() => {
      timerId = null;
      const err = new Error(url + " timed out after " + timeoutMs + "ms");
      err.name = "TimeoutError";
      controller.abort(err);
      finish(reject, err);
    }, timeoutMs);
    try {
      Promise.resolve(fetchFn(url, { signal: controller.signal })).then((v) => finish(resolve, v), (e) => finish(reject, e));
    } catch (e) {
      finish(reject, e);
    }
  });
}
