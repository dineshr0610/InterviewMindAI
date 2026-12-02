import re


def grounding_check(answer, chunks):
    norm = lambda s: re.sub(r"[ \t\n\r]+", " ", s.lower()).strip()
    normed = [norm(c) for c in chunks]
    positions = [i for i, ch in enumerate(answer) if ch == '"']
    issues = []
    for q in range(len(positions) // 2):
        start, end = positions[2 * q], positions[2 * q + 1]
        span = norm(answer[start + 1:end])
        label = "q%d" % (q + 1)
        markers = []
        j = end + 1
        while True:
            k = j
            while k < len(answer) and answer[k] in " \t\n\r":
                k += 1
            m = re.match(r"\[([0-9]{1,6})\]", answer[k:])
            if not m:
                break
            markers.append(int(m.group(1)))
            j = k + m.end()
        if not span:
            issues.append(label + " EMPTY")
            continue
        if not markers:
            issues.append(label + " UNCITED")
            continue
        grounded = False
        for n in markers:
            if 1 <= n <= len(chunks):
                if span in normed[n - 1]:
                    grounded = True
            else:
                issues.append("%s INVALID %d" % (label, n))
        if not grounded:
            issues.append(label + " UNGROUNDED")
    return issues
