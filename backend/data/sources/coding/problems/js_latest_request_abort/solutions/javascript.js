function createLatestFetcher(fetchFn) {
  let current = null;
  const abortCurrent = () => {
    if (!current) return;
    const entry = current;
    current = null;
    entry.controller.abort();
    entry.reject(new DOMException("The request was superseded", "AbortError"));
  };
  return {
    request(url) {
      abortCurrent();
      return new Promise((resolve, reject) => {
        const entry = { controller: new AbortController(), reject };
        current = entry;
        let pending;
        try {
          pending = Promise.resolve(fetchFn(url, { signal: entry.controller.signal }));
        } catch (e) {
          current = null;
          reject(e);
          return;
        }
        pending.then(
          (value) => { if (current === entry) { current = null; resolve(value); } },
          (error) => { if (current === entry) { current = null; reject(error); } },
        );
      });
    },
    cancel() {
      abortCurrent();
    },
  };
}
