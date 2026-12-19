from __future__ import annotations

import time

from app.core.errors import RateLimited

_buckets: dict[str, list[float]] = {}


def hit(key: str, limit: int, window: float = 60.0) -> None:
    now = time.monotonic()
    stamps = [stamp for stamp in _buckets.get(key, []) if now - stamp < window]
    if len(stamps) >= limit:
        raise RateLimited("Too many messages. Wait a minute and try again.")
    stamps.append(now)
    _buckets[key] = stamps
