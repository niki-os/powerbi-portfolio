"""Load and validate the source registry and runtime settings."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


class ConfigError(Exception):
    """The project configuration cannot be used."""


@dataclass
class SourceSpec:
    id: str
    family: str
    classification: str
    strategy: str
    raw: dict


@dataclass
class RetrySettings:
    max_attempts: int
    base_delay_seconds: float
    max_delay_seconds: float


@dataclass
class ProjectConfig:
    root: Path
    config_version: str
    sources: dict[str, SourceSpec]
    groups: dict[str, list[str]]
    retry: RetrySettings
    max_polls: int
    poll_interval_seconds: float
    overlap_days: int
    smoke_window: dict
    runtime_dir_name: str
    raw_settings: dict = field(repr=False)


def _read_json(path: Path) -> dict:
    if not path.is_file():
        raise ConfigError(f"Missing configuration file: {path.name}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise ConfigError(f"{path.name} must contain a JSON object")
    return payload


def load_project(root: Path) -> ProjectConfig:
    root = root.resolve()
    sources_payload = _read_json(root / "config" / "sources.json")
    settings = _read_json(root / "config" / "ingestion.json")
    entries = sources_payload.get("sources")
    if not isinstance(entries, list) or not entries:
        raise ConfigError("sources.json must contain a non-empty sources array")
    sources: dict[str, SourceSpec] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise ConfigError("Each source entry must be an object")
        source_id = entry.get("id")
        if not isinstance(source_id, str) or not source_id:
            raise ConfigError("Every source requires a string id")
        if source_id in sources:
            raise ConfigError(f"Duplicate source identifier: {source_id}")
        for key in ("family", "classification", "strategy"):
            if not isinstance(entry.get(key), str) or not entry[key]:
                raise ConfigError(f"{source_id} is missing {key}")
        if entry["strategy"] in {"snapshot_paginated", "incremental_daily", "async_scan"}:
            for key in ("method", "service", "path", "pagination"):
                if not isinstance(entry.get(key), str) or not entry[key]:
                    raise ConfigError(f"{source_id} is missing {key}")
        if entry["strategy"] in {"supplementary_records", "supplementary_document"}:
            if not isinstance(entry.get("file"), str) or not entry["file"]:
                raise ConfigError(f"{source_id} is missing file")
        sources[source_id] = SourceSpec(
            id=source_id,
            family=entry["family"],
            classification=entry["classification"],
            strategy=entry["strategy"],
            raw=entry,
        )
    groups_raw = sources_payload.get("groups", {})
    if not isinstance(groups_raw, dict):
        raise ConfigError("groups must be an object")
    groups: dict[str, list[str]] = {}
    for name, members in groups_raw.items():
        if not isinstance(members, list) or not all(isinstance(item, str) for item in members):
            raise ConfigError(f"Group {name} must be a list of source ids")
        missing = [item for item in members if item not in sources]
        if missing:
            raise ConfigError(f"Group {name} references unknown sources: {', '.join(missing)}")
        groups[name] = list(members)
    retry_raw = settings.get("retry", {})
    try:
        retry = RetrySettings(
            max_attempts=int(retry_raw["max_attempts"]),
            base_delay_seconds=float(retry_raw["base_delay_seconds"]),
            max_delay_seconds=float(retry_raw["max_delay_seconds"]),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ConfigError("ingestion.json retry settings are incomplete") from exc
    if retry.max_attempts < 1:
        raise ConfigError("max_attempts must be at least 1")
    scanner = settings.get("scanner", {})
    window = settings.get("smoke_window", {})
    if not isinstance(window.get("start"), str) or not isinstance(window.get("end"), str):
        raise ConfigError("smoke_window start and end are required")
    return ProjectConfig(
        root=root,
        config_version=str(settings.get("config_version", "unversioned")),
        sources=sources,
        groups=groups,
        retry=retry,
        max_polls=int(scanner.get("max_polls", 5)),
        poll_interval_seconds=float(scanner.get("poll_interval_seconds", 0)),
        overlap_days=int(settings.get("incremental", {}).get("overlap_days", 1)),
        smoke_window=window,
        runtime_dir_name=str(settings.get("runtime_dir", "runtime")),
        raw_settings=settings,
    )
