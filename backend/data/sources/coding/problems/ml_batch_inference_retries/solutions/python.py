import heapq

def schedule_batch_inference(durations, fail_attempts, workers, max_retries, backoff_base):
    n = len(durations)
    ready = [(0, i) for i in range(n)]
    heapq.heapify(ready)
    free = [0] * workers
    finish = [-1] * n
    attempts = [0] * n
    failed = []
    makespan = 0
    while ready:
        r, i = heapq.heappop(ready)
        f = heapq.heappop(free)
        end = max(r, f) + durations[i]
        heapq.heappush(free, end)
        makespan = max(makespan, end)
        attempts[i] += 1
        if attempts[i] <= fail_attempts[i]:
            if attempts[i] > max_retries:
                failed.append(i)
            else:
                heapq.heappush(ready, (end + backoff_base * 2 ** (attempts[i] - 1), i))
        else:
            finish[i] = end
    return {"finish_times": finish, "attempts": attempts, "failed": sorted(failed), "makespan": makespan}
