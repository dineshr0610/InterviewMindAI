import heapq
from collections import deque


def event_loop_log(script):
    out = []
    microtasks = deque()
    timers = []
    state = {"now": 0, "seq": 0}

    def run(body):
        for op in body:
            kind = op["op"]
            if kind == "log":
                out.append(op["msg"])
            elif kind == "micro":
                microtasks.append(op["body"])
            elif kind == "timeout":
                heapq.heappush(timers, (state["now"] + op["delay"], state["seq"], op["body"]))
                state["seq"] += 1

    def drain():
        while microtasks:
            run(microtasks.popleft())

    run(script)
    drain()
    while timers:
        due, _, body = heapq.heappop(timers)
        state["now"] = due
        run(body)
        drain()
    return out
