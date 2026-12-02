function canaryDecision(windows, policy) {
  let streak = 0, healthy = 0, violations = 0;
  const done = (decision, window) => ({ decision, window, healthy, violations });
  for (let i = 0; i < windows.length; i++) {
    const w = windows[i];
    if (w.requests < policy.min_requests) continue;
    if (w.canary_error >= policy.hard_error_limit) return done("rollback", i);
    const errBad = w.canary_error - w.baseline_error > policy.max_error_delta;
    const latBad = w.canary_p99_ms > w.baseline_p99_ms * policy.max_latency_ratio;
    if (errBad || latBad) {
      streak++; violations++;
      if (streak >= policy.consecutive_violations) return done("rollback", i);
    } else {
      streak = 0; healthy++;
      if (healthy >= policy.required_healthy) return done("promote", i);
    }
  }
  return done("continue", -1);
}
