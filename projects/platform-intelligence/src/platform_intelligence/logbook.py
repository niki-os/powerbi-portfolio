"""JSONL execution log. Every record is labeled as simulator output."""

from __future__ import annotations

import json
from pathlib import Path

from platform_intelligence.bronze import atomic_write_text
from platform_intelligence.clock import Clock


class ExecutionLog:
    def __init__(self, runtime_root: Path, run_id: str, clock: Clock):
        self.path = runtime_root / "logs" / f"{run_id}.jsonl"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.clock = clock
        self._lines: list[str] = []

    def event(self, event: str, **fields) -> None:
        record = {
            "at": self.clock.now().isoformat(),
            "event": event,
            "origin": "simulator",
            "note": "Simulated transport. This is not a Microsoft tenant observation.",
        }
        record.update(fields)
        line = json.dumps(record, sort_keys=True)
        self._lines.append(line)
        with self.path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(line + "\n")

    def write_summary(self, summary: str) -> str:
        path = self.path.with_suffix(".summary.txt")
        atomic_write_text(path, summary)
        return str(path.name)
