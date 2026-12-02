function countLogLevels(lines) {
  const wanted = new Set(["DEBUG", "INFO", "WARN", "ERROR"]);
  const counts = {};
  for (const line of lines) {
    const first = line.trim().split(/\s+/)[0];
    if (!first) continue;
    const level = first.toUpperCase();
    if (wanted.has(level)) counts[level] = (counts[level] || 0) + 1;
  }
  return counts;
}
