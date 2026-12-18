"""Append-oriented Bronze storage. Payloads are stored as received."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from platform_intelligence.models import StoredArtifact


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def atomic_write_bytes(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    os.replace(temporary, path)


def atomic_write_text(path: Path, text: str) -> None:
    atomic_write_bytes(path, text.encode("utf-8"))


class BronzeStore:
    def __init__(self, runtime_root: Path):
        self.runtime_root = runtime_root
        self.bronze_root = runtime_root / "bronze"

    def run_dir(self, source_id: str, period: str, run_id: str) -> Path:
        return self.bronze_root / source_id / period / run_id

    def write_payload(
        self,
        source_id: str,
        period: str,
        run_id: str,
        sequence: int,
        body: bytes,
        metadata: dict,
        record_count: int | None,
        status_code: int,
    ) -> StoredArtifact:
        directory = self.run_dir(source_id, period, run_id)
        name = f"payload-{sequence:04d}.json"
        atomic_write_bytes(directory / name, body)
        meta_name = f"payload-{sequence:04d}.meta.json"
        atomic_write_text(directory / meta_name, json.dumps(metadata, indent=2, sort_keys=True) + "\n")
        relative = Path("bronze") / source_id / period / run_id / name
        return StoredArtifact(
            relative_path=relative.as_posix(),
            sha256=sha256_bytes(body),
            record_count=record_count,
            status_code=status_code,
            byte_size=len(body),
        )

    def write_bytes(self, relative_parts: tuple[str, ...], payload: bytes) -> str:
        path = self.bronze_root.joinpath(*relative_parts)
        atomic_write_bytes(path, payload)
        return Path("bronze").joinpath(*relative_parts).as_posix()

    def write_manifest(self, source_id: str, period: str, run_id: str, manifest: dict) -> str:
        directory = self.run_dir(source_id, period, run_id)
        atomic_write_text(directory / "manifest.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
        return (Path("bronze") / source_id / period / run_id / "manifest.json").as_posix()


def combined_sha256(artifacts: list[StoredArtifact], bodies: list[bytes]) -> str:
    digest = hashlib.sha256()
    for body in bodies:
        digest.update(body)
    if not bodies and artifacts:
        for artifact in artifacts:
            digest.update(artifact.sha256.encode("utf-8"))
    return digest.hexdigest()
