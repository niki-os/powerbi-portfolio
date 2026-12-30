"""Append-oriented Bronze storage. Payloads are stored as received."""

from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
from pathlib import Path

from platform_intelligence.bronze_layer import BronzeEvidenceLayer
from platform_intelligence.models import StoredArtifact


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def atomic_write_bytes(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.parent / f"{uuid.uuid4().hex[:12]}.tmp"
    temporary.write_bytes(payload)
    last_error = None
    for _ in range(8):
        try:
            os.replace(temporary, path)
            return
        except OSError as exc:
            last_error = exc
            if path.is_file():
                existing = path.read_bytes()
                temporary.unlink(missing_ok=True)
                if existing == payload:
                    return
            time.sleep(0.01)
    temporary.unlink(missing_ok=True)
    raise last_error


def atomic_write_text(path: Path, text: str) -> None:
    atomic_write_bytes(path, text.encode("utf-8"))


class BronzeStore:
    def __init__(self, runtime_root: Path):
        self.runtime_root = runtime_root
        self.bronze_root = runtime_root / "bronze"
        self.evidence = BronzeEvidenceLayer(runtime_root)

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
        recorded = dict(metadata)
        recorded.setdefault("legacy_path", relative.as_posix())
        recorded.setdefault("period", period)
        self.evidence.persist_payload(
            source_id=source_id,
            period=period,
            run_id=run_id,
            sequence=sequence,
            body=body,
            metadata=recorded,
            status_code=status_code,
            resource_id=str(metadata.get("resource_id") or metadata.get("report_id") or metadata.get("semantic_model_id") or ""),
        )
        return StoredArtifact(
            relative_path=relative.as_posix(),
            sha256=sha256_bytes(body),
            record_count=record_count,
            status_code=status_code,
            byte_size=len(body),
        )

    def write_bytes(self, relative_parts: tuple[str, ...], payload: bytes, metadata: dict | None = None) -> str:
        path = self.bronze_root.joinpath(*relative_parts)
        atomic_write_bytes(path, payload)
        relative = Path("bronze").joinpath(*relative_parts).as_posix()
        if relative_parts and relative_parts[-1] in {"original.json", "payload-0001.json"}:
            source_id = relative_parts[0]
            period = relative_parts[1] if len(relative_parts) > 1 else ""
            run_id = relative_parts[2] if len(relative_parts) > 2 else "unknown"
            origin = "supplementary" if str(source_id).startswith("supplementary.") else "simulated_api"
            self.evidence.persist_payload(
                source_id=source_id,
                period=period,
                run_id=run_id,
                sequence=1,
                body=payload,
                metadata={**(metadata or {}), "legacy_path": relative, "origin": origin, "evidence_origin": origin, "period": period, "run_id": (metadata or {}).get("run_id") or run_id, "acquisition_execution_id": (metadata or {}).get("acquisition_execution_id") or run_id, "completeness": (metadata or {}).get("completeness") or "complete"},
                status_code=200,
            )
        return relative

    def write_manifest(self, source_id: str, period: str, run_id: str, manifest: dict) -> str:
        directory = self.run_dir(source_id, period, run_id)
        atomic_write_text(directory / "manifest.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
        self.evidence.store.put_manifest("tasks", f"{source_id}-{run_id}", {"source_id": source_id, "period": period, "run_id": run_id, "legacy_manifest": manifest, "immutable": True})
        return (Path("bronze") / source_id / period / run_id / "manifest.json").as_posix()


def combined_sha256(artifacts: list[StoredArtifact], bodies: list[bytes]) -> str:
    digest = hashlib.sha256()
    for body in bodies:
        digest.update(body)
    if not bodies and artifacts:
        for artifact in artifacts:
            digest.update(artifact.sha256.encode("utf-8"))
    return digest.hexdigest()
