def count_log_levels(lines):
    counts = {}
    for line in lines:
        parts = line.split(maxsplit=1)
        if not parts:
            continue
        level = parts[0].upper()
        if level in ("DEBUG", "INFO", "WARN", "ERROR"):
            counts[level] = counts.get(level, 0) + 1
    return counts
