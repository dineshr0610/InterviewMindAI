function scheduleBatchInference(durations, failAttempts, workers, maxRetries, backoffBase) {
  const n = durations.length;
  const readyAt = new Array(n).fill(0), attempts = new Array(n).fill(0), finish = new Array(n).fill(-1);
  const pending = new Set([...Array(n).keys()]);
  const free = new Array(workers).fill(0);
  const failed = [];
  let makespan = 0;
  while (pending.size > 0) {
    let pick = -1;
    for (const i of pending) if (pick === -1 || readyAt[i] < readyAt[pick] || (readyAt[i] === readyAt[pick] && i < pick)) pick = i;
    let w = 0;
    for (let k = 1; k < workers; k++) if (free[k] < free[w]) w = k;
    const end = Math.max(free[w], readyAt[pick]) + durations[pick];
    free[w] = end;
    makespan = Math.max(makespan, end);
    attempts[pick]++;
    if (attempts[pick] <= failAttempts[pick]) {
      if (attempts[pick] > maxRetries) { failed.push(pick); pending.delete(pick); }
      else readyAt[pick] = end + backoffBase * 2 ** (attempts[pick] - 1);
    } else { finish[pick] = end; pending.delete(pick); }
  }
  return { finish_times: finish, attempts, failed: failed.sort((a, b) => a - b), makespan };
}
