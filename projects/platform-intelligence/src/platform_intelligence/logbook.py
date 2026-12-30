"""JSONL execution log. Every record is labeled as simulator output."""

from __future__ import annotations

import json
from pathlib import Path

from platform_intelligence.bronze import atomic_write_text
from platform_intelligence.clock import Clock


SENSITIVE = (
    "authorization",
    "access_token",
    "client_secret",
    "token",
    "expression",
    "connectiondetails",
    "connectionstring",
    "filterexpression",
    "body",
    "payload",
    "definition",
    "parts",
    "connectionstring",
)


def _sanitize(value):
    if isinstance(value, dict):
        cleaned = {}
        for key, item in value.items():
            if str(key).lower() in SENSITIVE or "secret" in str(key).lower():
                cleaned[key] = "[redacted]"
            else:
                cleaned[key] = _sanitize(item)
        return cleaned
    if isinstance(value, list):
        return [_sanitize(item) for item in value]
    if isinstance(value, str) and value.lower().startswith("bearer "):
        return "[redacted]"
    return value


class ExecutionLog:
    def __init__(self, runtime_root: Path, run_id: str, clock: Clock, origin: str = "simulator"):
        self.path = runtime_root / "logs" / f"{run_id}.jsonl"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.clock = clock
        self.origin = origin
        self._lines: list[str] = []

    def event(self, event: str, **fields) -> None:
        record = {
            "at": self.clock.now().isoformat(),
            "event": event,
            "origin": self.origin,
            "note": "Demonstration or local transport. This is not a live Microsoft tenant observation.",
        }
        record.update(_sanitize(fields))
        line = json.dumps(record, sort_keys=True)
        self._lines.append(line)
        with self.path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(line + "\n")

    def write_summary(self, summary: str) -> str:
        path = self.path.with_suffix(".summary.txt")
        atomic_write_text(path, summary)
        return str(path.name)
