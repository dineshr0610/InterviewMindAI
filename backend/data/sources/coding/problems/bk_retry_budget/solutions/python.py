_RETRYABLE = {"ERR", "429", "502", "503", "504"}


def run_client(max_attempts, base, cap, ratio, reserve, requests):
    started = retries = 0
    out = []
    for method, key, attempts in requests:
        started += 1
        items = attempts.split(",")
        n = waited = 0
        note = ""
        while True:
            item = items[min(n, len(items) - 1)]
            n += 1
            code, _, after = item.partition(":")
            if code not in _RETRYABLE:
                break
            if not (method in ("GET", "HEAD", "PUT", "DELETE") or key == "yes") or n >= max_attempts:
                break
            if not retries < started * ratio // 100 + reserve:
                note = " budget"
                break
            delay = min(cap, base * 2 ** (n - 1))
            if after:
                delay = max(delay, int(after) * 1000)
            waited += delay
            retries += 1
        out.append("%s attempts=%d waited=%d%s" % (code, n, waited, note))
    return out
