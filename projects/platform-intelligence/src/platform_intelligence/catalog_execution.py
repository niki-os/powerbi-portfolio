"""Load and validate the DE-04 executable source catalog."""

from __future__ import annotations

import json
import re
from pathlib import Path

from platform_intelligence.source_contracts import ContractError, _cycle

EXECUTABLE_STRATEGIES = {
    "modified_discovery",
    "async_scan",
    "time_window",
    "resource_scoped",
    "paginated_snapshot",
    "supplementary_intake",
    "external_intake",
    "unsupported",
}
CHECKPOINT_STRATEGIES = {
    "scan_start",
    "scan_id",
    "utc_day",
    "dataset_id",
    "snapshot",
    "workspace_id",
    "report_id",
    "semantic_model_id",
    "user_id",
    "group_id",
    "file_checksum",
    "event_id",
    "export",
}


def executable_catalog_path(project_root: Path) -> Path:
    return project_root / "config" / "contracts" / "source-catalog-2.json"


def load_executable_catalog(project_root: Path) -> dict:
    path = executable_catalog_path(project_root)
    if not path.is_file():
        raise ContractError(f"Missing executable catalog: {path.name}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    errors = validate_executable_catalog(payload, project_root)
    if errors:
        raise ContractError("; ".join(errors))
    return payload


def validate_executable_catalog(catalog: dict, project_root: Path | None = None) -> list[str]:
    errors: list[str] = []
    if catalog.get("catalog_version") != "source-catalog-2":
        errors.append("catalog_version must be source-catalog-2")
    sources = catalog.get("sources")
    if not isinstance(sources, list) or not sources:
        return errors + ["sources must be a non-empty array"]
    policies = {}
    if project_root is not None:
        policy_path = project_root / "config" / "rate-limits.json"
        if policy_path.is_file():
            policies = json.loads(policy_path.read_text(encoding="utf-8")).get("policies") or {}
    ids: list[str] = []
    graph: dict[str, list[str]] = {}
    for source in sources:
        source_id = source.get("id")
        if not isinstance(source_id, str) or not source_id:
            errors.append("source id is required")
            continue
        ids.append(source_id)
        execution = source.get("execution") or {}
        strategy = execution.get("strategy")
        if strategy not in EXECUTABLE_STRATEGIES:
            errors.append(f"{source_id} has unsupported execution strategy {strategy}")
        checkpoint = execution.get("checkpoint_strategy")
        if checkpoint not in CHECKPOINT_STRATEGIES:
            errors.append(f"{source_id} has unsupported checkpoint strategy {checkpoint}")
        policy = execution.get("rate_limit_policy")
        if not policy:
            errors.append(f"{source_id} is missing a rate-limit policy reference")
        elif policies and policy not in policies:
            errors.append(f"{source_id} references unknown rate-limit policy {policy}")
        path = ((source.get("endpoint") or {}).get("path") or "")
        if re.search(r"\{[^}]*_[^}]*\}", path):
            errors.append(f"{source_id} still uses a legacy snake_case path placeholder")
        required = execution.get("required_parameters") or []
        placeholders = re.findall(r"\{([^}]+)\}", path)
        if sorted(required) != sorted(placeholders):
            errors.append(f"{source_id} required parameters do not match path placeholders")
        parents = list((source.get("dependencies") or {}).get("depends_on") or [])
        graph[source_id] = parents
        fanout = execution.get("fanout")
        if parents and execution.get("discovery_role") == "root":
            errors.append(f"{source_id} has dependencies but is marked as a root source")
        if fanout not in {None, "none", "batch_100", "per_workspace", "per_dataset", "per_report", "per_group", "per_group_direct", "per_group_transitive", "per_user"} and fanout:
            if not str(fanout).startswith("per_") and fanout != "batch_100":
                errors.append(f"{source_id} has unsupported fan-out {fanout}")
        if source.get("classification") == "supplementary" and source.get("endpoint"):
            errors.append(f"{source_id} supplementary source must not declare an API endpoint")
        if source.get("classification") == "api" and strategy == "supplementary_intake":
            errors.append(f"{source_id} API source must not use supplementary intake")
        if source.get("id") in {"graph.license_details", "powerbi.gateways"} and strategy != "unsupported":
            errors.append(f"{source_id} must remain unsupported for unattended acquisition")
        preview = (source.get("documentation") or {}).get("status") == "preview" or source.get("acquisition_viability") == "optional_preview_api"
        if preview and "core" in (execution.get("profiles") or []):
            errors.append(f"{source_id} Preview source must not be enabled in the Core profile")
        if source.get("acquisition_viability") == "unsupported" and strategy not in {"unsupported", "supplementary_intake"}:
            if source.get("authentication", {}).get("unattended_supported") is not False and strategy != "unsupported":
                errors.append(f"{source_id} unsupported source must not be executable")
    duplicates = sorted({item for item in ids if ids.count(item) > 1})
    for item in duplicates:
        errors.append(f"Duplicate source identifier: {item}")
    known = set(ids)
    for source_id, parents in graph.items():
        for parent in parents:
            if parent not in known:
                errors.append(f"{source_id} depends on unknown source {parent}")
    cycle = _cycle(graph)
    if cycle:
        errors.append("Dependency cycle: " + " -> ".join(cycle))
    return errors


def load_rate_limits(project_root: Path) -> dict:
    path = project_root / "config" / "rate-limits.json"
    return json.loads(path.read_text(encoding="utf-8"))


def load_profile(project_root: Path, profile_id: str) -> dict:
    path = project_root / "config" / "profiles" / f"{profile_id}.json"
    if not path.is_file():
        raise ContractError(f"Unknown demonstration profile {profile_id}")
    return json.loads(path.read_text(encoding="utf-8"))
