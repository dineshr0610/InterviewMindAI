// independent approach: async worker loops sharing an index
async function runPool<T>(tasks: Array<() => Promise<T> | T>, limit: number): Promise<T[]> {
  if (!(Number.isInteger(limit) && limit >= 1)) throw new RangeError("limit must be >= 1");
  const results: T[] = new Array(tasks.length);
  let cursor = 0;
  let stop = false;
  const worker = async (): Promise<void> => {
    while (!stop && cursor < tasks.length) {
      const index = cursor;
      cursor += 1;
      try {
        results[index] = await tasks[index]();
      } catch (err) {
        stop = true;
        throw err;
      }
    }
  };
  const workers: Promise<void>[] = [];
  for (let w = 0; w < Math.min(limit, tasks.length); w++) workers.push(worker());
  await new Promise<void>((resolve, reject) => {
    let finished = 0;
    if (workers.length === 0) resolve();
    for (const w of workers) {
      w.then(() => { finished += 1; if (finished === workers.length) resolve(); }, reject);
    }
  });
  return results;
}
