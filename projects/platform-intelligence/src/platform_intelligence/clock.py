"""Injectable clock and sleeper so tests do not wait on real delays."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


class Clock:
    def now(self) -> datetime:
        return datetime.now(timezone.utc)


@dataclass
class FixedClock(Clock):
    instant: datetime

    def now(self) -> datetime:
        return self.instant


class Sleeper:
    def sleep(self, seconds: float) -> None:
        if seconds > 0:
            import time

            time.sleep(seconds)


@dataclass
class RecordingSleeper(Sleeper):
    delays: list[float] = field(default_factory=list)

    def sleep(self, seconds: float) -> None:
        self.delays.append(seconds)
