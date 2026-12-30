"""Scanner metadata capability configuration and documented query mapping."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from platform_intelligence.source_contracts import ContractError

CAPABILITY_NAMES = (
    "lineage",
    "datasource_details",
    "dataset_schema",
    "dataset_expressions",
    "artifact_users",
)
QUERY_PARAMETERS = {
    "lineage": "lineage",
    "datasource_details": "datasourceDetails",
    "dataset_schema": "datasetSchema",
    "dataset_expressions": "datasetExpressions",
    "artifact_users": "getArtifactUsers",
}
DEFAULTS = {name: True for name in CAPABILITY_NAMES}


def capabilities_path(project_root: Path) -> Path:
    return project_root / "config" / "scanner-capabilities.json"


def _require_bool_map(payload: dict, label: str) -> dict[str, bool]:
    if not isinstance(payload, dict):
        raise ContractError(f"{label} must be an object.")
    unknown = sorted(set(payload) - set(CAPABILITY_NAMES))
    if unknown:
        raise ContractError(f"{label} contains unknown capabilities: {', '.join(unknown)}")
    resolved = dict(DEFAULTS)
    for name in CAPABILITY_NAMES:
        if name not in payload:
            continue
        value = payload[name]
        if not isinstance(value, bool):
            raise ContractError(f"{label}.{name} must be a boolean.")
        resolved[name] = value
    return resolved


def validate_capability_combination(capabilities: dict[str, bool]) -> None:
    if capabilities.get("dataset_expressions") and not capabilities.get("dataset_schema"):
        raise ContractError(
            "dataset_expressions requires dataset_schema. The DAX and mashup expression tenant setting can be enabled only when detailed metadata scanning is enabled. Configuration was not changed."
        )


def load_scanner_capabilities(project_root: Path, profile: dict | None = None) -> dict:
    path = capabilities_path(project_root)
    if not path.is_file():
        raise ContractError("Missing config/scanner-capabilities.json")
    document = json.loads(path.read_text(encoding="utf-8"))
    if document.get("config_version") != "scanner-capabilities-1":
        raise ContractError("scanner capability config_version must be scanner-capabilities-1")
    mapping = document.get("query_parameters") or {}
    if mapping != QUERY_PARAMETERS:
        raise ContractError("scanner capability query parameter mapping does not match the documented getInfo flags")
    capabilities = _require_bool_map(document.get("capabilities") or {}, "capabilities")
    source = "config/scanner-capabilities.json"
    overlay = (profile or {}).get("scanner_capabilities")
    if overlay is not None:
        capabilities = _require_bool_map({**capabilities, **overlay} if isinstance(overlay, dict) else overlay, "profile.scanner_capabilities")
        source = "profile.scanner_capabilities"
    validate_capability_combination(capabilities)
    fingerprint = capability_fingerprint(capabilities)
    return {
        "config_version": document["config_version"],
        "source": source,
        "capabilities": capabilities,
        "query_parameters": dict(QUERY_PARAMETERS),
        "fingerprint": fingerprint,
        "query": query_pairs(capabilities),
    }


def query_pairs(capabilities: dict[str, bool]) -> tuple[tuple[str, str], ...]:
    return tuple((QUERY_PARAMETERS[name], "True" if capabilities[name] else "False") for name in CAPABILITY_NAMES)


def capability_fingerprint(capabilities: dict[str, bool]) -> str:
    canonical = json.dumps({name: bool(capabilities[name]) for name in CAPABILITY_NAMES}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def parse_query_flags(query: dict[str, str]) -> dict[str, bool | None]:
    parsed: dict[str, bool | None] = {}
    for name, parameter in QUERY_PARAMETERS.items():
        if parameter not in query:
            parsed[name] = None
            continue
        value = str(query[parameter]).strip().lower()
        if value in {"true", "1"}:
            parsed[name] = True
        elif value in {"false", "0"}:
            parsed[name] = False
        else:
            raise ContractError(f"Scanner query parameter {parameter} must be true or false.")
    return parsed
