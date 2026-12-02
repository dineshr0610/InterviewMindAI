async function retry(task, options) {
  const { retries, baseMs, factor = 2, maxMs = Infinity, shouldRetry = () => true, sleep, signal } = options;
  for (let attempt = 1; ; attempt++) {
    if (signal && signal.aborted) throw signal.reason;
    try {
      return await task(attempt);
    } catch (err) {
      if (attempt > retries || !shouldRetry(err, attempt)) throw err;
      const hinted = err && typeof err.retryAfterMs === "number" ? err.retryAfterMs : baseMs * factor ** (attempt - 1);
      await sleep(Math.min(maxMs, hinted));
      if (signal && signal.aborted) throw signal.reason;
    }
  }
}
