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


def submit(fn: Callable[..., Any], *args: Any) -> Future:
    global _executor
    with _lock:
        if _executor is None:
            _executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ai-background")
        return _executor.submit(fn, *args)
