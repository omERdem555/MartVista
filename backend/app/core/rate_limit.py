import asyncio
from collections import deque
from dataclasses import dataclass
from math import ceil
from time import monotonic
from typing import Deque, Dict, Optional, Tuple


@dataclass(frozen=True)
class RateLimitRule:
    limit: int
    window_seconds: int
    message: str


KIMLIK_RATE_LIMITLERI = {
    "/api/kimlik/giris": RateLimitRule(
        limit=5,
        window_seconds=60,
        message=(
            "Çok fazla başarısız giriş denemesi. "
            "Lütfen bir dakika sonra yeniden deneyin."
        ),
    ),
    "/api/kimlik/kayit": RateLimitRule(
        limit=5,
        window_seconds=60 * 60,
        message=(
            "Çok fazla kayıt başvurusu gönderildi. "
            "Lütfen daha sonra yeniden deneyin."
        ),
    ),
}

QR_OTURUM_RATE_LIMITI = RateLimitRule(
    limit=20,
    window_seconds=60,
    message=(
        "Çok fazla QR masa giriş denemesi. "
        "Lütfen bir dakika sonra yeniden deneyin."
    ),
)


class InMemoryRateLimiter:
    def __init__(self, maximum_buckets: int = 10000) -> None:
        self._attempts: Dict[Tuple[str, str], Deque[float]] = {}
        self._lock = asyncio.Lock()
        self._maximum_buckets = maximum_buckets
        self._next_cleanup = 0.0
        self._maximum_window = max(
            rule.window_seconds for rule in KIMLIK_RATE_LIMITLERI.values()
        )

    async def reserve(
        self,
        key: Tuple[str, str],
        rule: RateLimitRule,
    ) -> Tuple[Optional[float], Optional[int]]:
        now = monotonic()
        async with self._lock:
            attempts = self._attempts.setdefault(key, deque())
            while attempts and now - attempts[0] >= rule.window_seconds:
                attempts.popleft()

            if len(attempts) >= rule.limit:
                retry_after = max(
                    1,
                    ceil(rule.window_seconds - (now - attempts[0])),
                )
                return None, retry_after

            reservation = now
            attempts.append(reservation)
            self._cleanup_if_needed(now)
            return reservation, None

    async def release(
        self,
        key: Tuple[str, str],
        reservation: float,
    ) -> None:
        async with self._lock:
            attempts = self._attempts.get(key)
            if attempts is None:
                return
            try:
                attempts.remove(reservation)
            except ValueError:
                return
            if not attempts:
                del self._attempts[key]

    def _cleanup_if_needed(self, now: float) -> None:
        if now < self._next_cleanup and len(self._attempts) < self._maximum_buckets:
            return

        self._next_cleanup = now + 60
        expired_before = now - self._maximum_window
        for key, attempts in tuple(self._attempts.items()):
            while attempts and attempts[0] <= expired_before:
                attempts.popleft()
            if not attempts:
                del self._attempts[key]

        while len(self._attempts) > self._maximum_buckets:
            oldest_key = min(
                self._attempts,
                key=lambda bucket: self._attempts[bucket][-1],
            )
            del self._attempts[oldest_key]
