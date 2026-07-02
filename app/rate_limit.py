import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from threading import Lock

from fastapi import HTTPException, status


@dataclass
class FixedWindowRateLimiter:
    """Simple per-process fixed-window limiter suitable for a prototype.

    Production note: replace this with Redis or another shared backend when running
    multiple workers/containers.
    """

    _events: dict[str, deque[float]] = field(default_factory=lambda: defaultdict(deque))
    _lock: Lock = field(default_factory=Lock)

    def check(self, key: str, limit: int, window_seconds: int) -> None:
        now = time.time()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._events[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded. Please try again later.",
                )
            bucket.append(now)


rate_limiter = FixedWindowRateLimiter()
