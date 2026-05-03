import time
from collections import defaultdict
from config import settings


class RateLimiter:
    def __init__(self) -> None:
        self._timestamps: dict[int, list[float]] = defaultdict(list)

    def is_allowed(self, user_id: int) -> bool:
        now = time.monotonic()
        window = 60.0
        ts = self._timestamps[user_id]
        # Remove timestamps older than 1 minute
        self._timestamps[user_id] = [t for t in ts if now - t < window]
        if len(self._timestamps[user_id]) >= settings.rate_limit_rpm:
            return False
        self._timestamps[user_id].append(now)
        return True


rate_limiter = RateLimiter()
