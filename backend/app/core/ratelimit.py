"""Simple in-process sliding-window rate limiter.

Limitation: state is per-process. Behind several workers/instances use a shared
store (e.g. Redis); documented as a known gap.
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque


class SlidingWindowLimiter:
    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, key: str, window: float, now: float) -> deque[float]:
        q = self._events[key]
        while q and q[0] <= now - window:
            q.popleft()
        return q

    def hit(self, key: str, limit: int, window_seconds: float) -> bool:
        """Record an event; return False if the limit is exceeded."""
        now = time.monotonic()
        with self._lock:
            q = self._prune(key, window_seconds, now)
            if len(q) >= limit:
                return False
            q.append(now)
            return True

    def count(self, key: str, window_seconds: float) -> int:
        with self._lock:
            return len(self._prune(key, window_seconds, time.monotonic()))

    def add(self, key: str) -> None:
        with self._lock:
            self._events[key].append(time.monotonic())

    def reset(self, key: str | None = None) -> None:
        with self._lock:
            if key is None:
                self._events.clear()
            else:
                self._events.pop(key, None)


limiter = SlidingWindowLimiter()
