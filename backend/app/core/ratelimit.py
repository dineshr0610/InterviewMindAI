"""Small in-memory sliding-window rate limiter (per process; use a shared store when running several workers)."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Callable, Deque, Dict, Optional

from fastapi import Depends, HTTPException, Request, status

from app.core.config import settings

_lock = threading.Lock()
_hits: Dict[str, Deque[float]] = defaultdict(deque)


def reset_rate_limits() -> None:
    with _lock:
        _hits.clear()


def check(key: str, limit: int, window_s: float) -> Optional[float]:
    """Record a hit. Returns None when allowed, else the seconds until a slot frees up."""
    now = time.monotonic()
    with _lock:
        q = _hits[key]
        while q and now - q[0] >= window_s:
            q.popleft()
        if len(q) >= limit:
            return max(1.0, window_s - (now - q[0]))
        q.append(now)
        if len(_hits) > 20000:  # bound memory: drop empty/expired keys
            for k in [k for k, v in _hits.items() if not v or now - v[-1] >= window_s][:5000]:
                _hits.pop(k, None)
    return None


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def rate_limit(bucket: str, limit: int, window_s: float, *, by_user: bool = False) -> Callable:
    """FastAPI dependency. by_user keys the budget on the signed-in user when sign-in is required, otherwise (and for
    anonymous guests) on the client IP."""
    if by_user:
        from app.core.auth import AuthUser, get_current_user

        async def dep_user(request: Request, user: AuthUser = Depends(get_current_user)) -> None:
            if user.is_guest or user.id is None:
                _enforce(f"{bucket}:ip:{_client_ip(request)}", limit, window_s)
            else:
                _enforce(f"{bucket}:u:{user.id}", limit, window_s)
        return dep_user

    async def dep_ip(request: Request) -> None:
        _enforce(f"{bucket}:ip:{_client_ip(request)}", limit, window_s)
    return dep_ip


def _enforce(key: str, limit: int, window_s: float) -> None:
    if not settings.RATE_LIMITS_ENABLED:
        return
    retry = check(key, limit, window_s)
    if retry is not None:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                            detail="Too many requests. Please slow down and try again shortly.",
                            headers={"Retry-After": str(int(retry) + 1)})
