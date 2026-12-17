"""Durable logical checkpoints. Physical runs stay in Bronze either way."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from platform_intelligence.bronze import atomic_write_text


@dataclass
class Checkpoint:
    source_id: str
    committed_watermark: str | None = None
    commits: list[dict] = field(default_factory=list)

    def has_commit(self, observation_start: str | None, observation_end: str | None, payload_sha256: str) -> bool:
        for commit in self.commits:
            if (
                commit.get("observation_start") == observation_start
                and commit.get("observation_end") == observation_end
                and commit.get("payload_sha256") == payload_sha256
            ):
                return True
        return False


class CheckpointStore:
    def __init__(self, runtime_root: Path):
        self.root = runtime_root / "checkpoints"

    def path_for(self, source_id: str) -> Path:
        return self.root / f"{source_id}.json"

    def load(self, source_id: str) -> Checkpoint:
        path = self.path_for(source_id)
        if not path.is_file():
            return Checkpoint(source_id=source_id)
        payload = json.loads(path.read_text(encoding="utf-8"))
        return Checkpoint(
            source_id=source_id,
            committed_watermark=payload.get("committed_watermark"),
            commits=list(payload.get("commits", [])),
        )

    def save(self, checkpoint: Checkpoint) -> None:
        body = {
            "source_id": checkpoint.source_id,
            "committed_watermark": checkpoint.committed_watermark,
            "commits": checkpoint.commits,
        }
        atomic_write_text(self.path_for(checkpoint.source_id), json.dumps(body, indent=2, sort_keys=True) + "\n")
