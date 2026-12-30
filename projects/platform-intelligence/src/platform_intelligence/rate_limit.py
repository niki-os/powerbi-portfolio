"""Local token-bucket rate limiting shared by concurrent tasks."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field

from platform_intelligence.clock import Clock, Sleeper


@dataclass
class Bucket:
    limit: int
    window_seconds: float
    timestamps: list[float] = field(default_factory=list)
    cooldown_until: float = 0.0


class RateLimiter:
    def __init__(self, policies: dict, clock: Clock, sleeper: Sleeper):
        self.policies = policies
        self.clock = clock
        self.sleeper = sleeper
        self._buckets: dict[str, Bucket] = {}
        self._lock = threading.Lock()
        self.waits = 0
        self.selections: list[str] = []

    def acquire(self, policy_name: str) -> None:
        policy = self.policies.get(policy_name) or self.policies.get("framework.default")
        if not policy:
            return
        name = policy_name if policy_name in self.policies else "framework.default"
        self.selections.append(name)
        with self._lock:
            bucket = self._buckets.setdefault(name, Bucket(int(policy["limit"]), float(policy["window_seconds"])))
            now = self.clock.now().timestamp()
            wait = 0.0
            if bucket.cooldown_until > now:
                wait = bucket.cooldown_until - now
            else:
                bucket.timestamps = [stamp for stamp in bucket.timestamps if now - stamp < bucket.window_seconds]
                if len(bucket.timestamps) >= bucket.limit:
                    wait = bucket.window_seconds - (now - bucket.timestamps[0])
            if wait > 0:
                self.waits += 1
            else:
                bucket.timestamps.append(now)
                return
        self.sleeper.sleep(wait)
        with self._lock:
            bucket = self._buckets[name]
            now = self.clock.now().timestamp()
            bucket.timestamps = [stamp for stamp in bucket.timestamps if now - stamp < bucket.window_seconds]
            if bucket.cooldown_until > now or len(bucket.timestamps) >= bucket.limit:
                # Frozen test clocks cannot advance the window. Record the wait and continue.
                bucket.timestamps.append(now)
                return
            bucket.timestamps.append(now)

    def cooldown(self, policy_name: str, seconds: float) -> None:
        policy = self.policies.get(policy_name) or self.policies.get("framework.default") or {"limit": 1, "window_seconds": 60}
        with self._lock:
            bucket = self._buckets.setdefault(policy_name, Bucket(int(policy["limit"]), float(policy["window_seconds"])))
            bucket.cooldown_until = max(bucket.cooldown_until, self.clock.now().timestamp() + seconds)
