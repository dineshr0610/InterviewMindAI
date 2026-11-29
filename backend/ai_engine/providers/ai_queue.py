"""One shared background queue for long local-model generations (RTX 2050, 4 GB VRAM).

Resume insights and final-report explanations are minute-long generations. Running two at once would make
Ollama hold two contexts (more VRAM, more CPU offload) and slow both, so every background generation goes
through this single worker thread. Interactive calls (interview questions and evaluations) are not queued here.
"""

from __future__ import annotations

import threading
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any, Callable, Optional

_executor: Optional[ThreadPoolExecutor] = None
_lock = threading.Lock()
_pending = 0


def _release(_future: Optional[Future] = None) -> None:
    global _pending
    with _lock:
        _pending = max(0, _pending - 1)


def submit(fn: Callable[..., Any], *args: Any) -> Future:
    """Queue ``fn(*args)`` on the single background worker.

    The busy counter is released by a done-callback, which runs on success, on error AND when the future is
    cancelled before it starts; a failed submit (e.g. executor shut down) releases it immediately. Otherwise a stuck
    counter would make busy() true forever and every interview question would silently come from the bank.
    """
    global _executor, _pending
    with _lock:
        if _executor is None:
            _executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ai-background")
        executor = _executor
        _pending += 1
    try:
        future = executor.submit(fn, *args)
    except BaseException:
        _release()
        raise
    future.add_done_callback(_release)   # outside the lock: it runs immediately if the future is already done
    return future


def busy() -> bool:
    """True while a background generation is queued or running (it holds the GPU for minutes)."""
    with _lock:
        return _pending > 0
