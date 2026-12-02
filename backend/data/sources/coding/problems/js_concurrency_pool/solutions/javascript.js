function runPool(tasks, limit) {
  if (!Number.isInteger(limit) || limit < 1) return Promise.reject(new RangeError("limit must be >= 1"));
  return new Promise((resolve, reject) => {
    const results = new Array(tasks.length);
    let next = 0, done = 0, failed = false;
    if (tasks.length === 0) return resolve(results);
    const launch = () => {
      if (failed || next >= tasks.length) return;
      const i = next++;
      let p;
      try {
        p = Promise.resolve(tasks[i]());
      } catch (e) {
        p = Promise.reject(e);
      }
      p.then((v) => {
        if (failed) return;
        results[i] = v;
        done++;
        if (done === tasks.length) resolve(results);
        else launch();
      }, (e) => {
        if (failed) return;
        failed = true;
        reject(e);
      });
    };
    for (let k = 0; k < Math.min(limit, tasks.length); k++) launch();
  });
}
