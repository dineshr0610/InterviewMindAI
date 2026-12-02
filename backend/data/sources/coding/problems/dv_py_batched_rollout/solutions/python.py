import queue
import threading


def rollout(hosts, deploy, batch_size, max_failures, max_workers):
    result = {"succeeded": [], "failed": [], "skipped": [], "aborted": False}
    failures = 0
    for start in range(0, len(hosts), batch_size):
        batch = hosts[start:start + batch_size]
        work = queue.Queue()
        for host in batch:
            work.put(host)
        status = {}

        def worker():
            while True:
                try:
                    host = work.get_nowait()
                except queue.Empty:
                    return
                try:
                    status[host] = bool(deploy(host))
                except Exception:
                    status[host] = False

        threads = [threading.Thread(target=worker) for _ in range(min(max_workers, len(batch)))]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        for host in batch:
            if status[host]:
                result["succeeded"].append(host)
            else:
                result["failed"].append(host)
                failures += 1
        if failures > max_failures:
            result["aborted"] = True
            result["skipped"] = list(hosts[start + batch_size:])
            break
    return result
