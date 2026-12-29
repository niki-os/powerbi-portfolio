"""Manifest-driven reader for committed Bronze evidence."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class BronzeExtract:
    source_id: str
    period: str
    run_id: str
    observation_start: str | None
    observation_end: str | None
    observation_at: str | None
    extracted_at: str | None
    completeness_status: str
    extraction_status: str
    logical_commit: str
    source_coverage: str
    source_classification: str
    request: str
    payloads: list[Path] = field(default_factory=list)
    manifest_path: Path | None = None
    trusted: bool = False
    checksum_ok: bool = False


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _request_for(runtime_root: Path, run_id: str) -> str:
    log_path = runtime_root / "logs" / f"{run_id}.jsonl"
    if not log_path.is_file():
        return ""
    for line in log_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        event = json.loads(line)
        if event.get("event") == "request" and event.get("request"):
            return str(event["request"])
    return ""


def discover_bronze(runtime_root: Path) -> list[BronzeExtract]:
    """Return every physical extraction, including incomplete attempts."""
    bronze_root = runtime_root / "bronze"
    extracts: list[BronzeExtract] = []
    if not bronze_root.is_dir():
        return extracts
    for manifest_path in sorted(bronze_root.rglob("manifest.json")):
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        run_dir = manifest_path.parent
        payloads: list[Path] = []
        checksum_ok = True
        for artifact in manifest.get("artifacts", []):
            relative = artifact.get("path", "")
            payload = runtime_root / relative
            if not payload.is_file():
                checksum_ok = False
                continue
            if artifact.get("sha256") and _sha256(payload) != artifact["sha256"]:
                checksum_ok = False
            payloads.append(payload)
        if not payloads:
            original = run_dir / "original.json"
            if original.is_file():
                payloads.append(original)
                expected = manifest.get("source_file_sha256") or (manifest.get("extra") or {}).get("source_file_sha256")
                if expected and _sha256(original) != expected:
                    checksum_ok = False
        extract = BronzeExtract(
            source_id=manifest["source_id"],
            period=manifest.get("period") or "",
            run_id=manifest["run_id"],
            observation_start=manifest.get("observation_start"),
            observation_end=manifest.get("observation_end"),
            observation_at=manifest.get("observation_at"),
            extracted_at=manifest.get("extracted_at"),
            completeness_status=manifest.get("completeness_status") or "incomplete",
            extraction_status=manifest.get("extraction_status") or "failed",
            logical_commit=manifest.get("logical_commit") or "not_committed",
            source_coverage=manifest.get("source_coverage") or "missing",
            source_classification=manifest.get("source_classification") or "",
            request=_request_for(runtime_root, manifest["run_id"]),
            payloads=payloads,
            manifest_path=manifest_path,
            checksum_ok=checksum_ok,
        )
        extract.trusted = (
            checksum_ok
            and extract.completeness_status == "complete"
            and extract.extraction_status in {"succeeded", "empty"}
            and extract.logical_commit in {"committed", "duplicate"}
        )
        extracts.append(extract)
    return extracts


def trusted_extracts(extracts: list[BronzeExtract]) -> list[BronzeExtract]:
    """Keep one trusted extract per source, request, and observation window.

    A duplicate logical commit can still be a different workspace or model when
    two responses happen to share a payload hash. Request identity separates those
    cases from a repeated extraction of the same window.
    """
    chosen: dict[tuple[str, str, str, str], BronzeExtract] = {}
    for extract in extracts:
        if not extract.trusted:
            continue
        key = (
            extract.source_id,
            extract.request or extract.run_id,
            extract.observation_start or "",
            extract.observation_end or "",
        )
        current = chosen.get(key)
        if current is None or (current.logical_commit != "committed" and extract.logical_commit == "committed"):
            chosen[key] = extract
    return list(chosen.values())


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))
