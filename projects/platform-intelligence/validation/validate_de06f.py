"""Independent DE-06F validation. Expected facts are derived from Bronze payloads and contracts."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.bronze_reader_v2 import BronzeEvidenceReader
from platform_intelligence.silver_v2.contracts import implemented_tables, load_contracts
from platform_intelligence.silver_v2.storage import table_to_rows

ROOT = Path(__file__).resolve().parents[1]
TENANT = "kinfield-fictional"


class Checker:
    def __init__(self) -> None:
        self.checks = []

    def check(self, name: str, condition: bool, detail: str) -> None:
        self.checks.append({"name": name, "ok": bool(condition), "detail": detail})
        if not condition:
            print(f"FAIL {name}: {detail}")


def independent_key(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


def load_runtime(output_root: Path, baseline: str) -> dict[str, list[dict]]:
    current = output_root / baseline / "silver-schema-0" / "current"
    tables = {}
    for folder in (current / "tables", current / "restricted"):
        if not folder.is_dir():
            continue
        for path in folder.glob("*.parquet"):
            tables[path.stem] = table_to_rows(pq.read_table(path))
    return tables


def bronze_payloads(runtime: Path) -> list[dict]:
    reader = BronzeEvidenceReader(runtime)
    rows = []
    for observation in reader.enumerate():
        payload = None
        payload_id = (observation.get("response") or {}).get("payload_id")
        completeness = (observation.get("outcome") or {}).get("completeness")
        if payload_id and completeness in {"complete", "partial"}:
            try:
                payload = json.loads(reader.get_payload(observation["observation_id"]).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                payload = None
        rows.append({"observation": observation, "payload": payload})
    return rows


def validate_tables(checker: Checker, tables: dict, label: str) -> None:
    contracts = load_contracts(ROOT)
    names = implemented_tables(contracts, ("DE-06B", "DE-06C", "DE-06D", "DE-06E", "DE-06F"))
    if "data_quality_issue" not in names:
        names.append("data_quality_issue")
    checker.check(f"{label}.catalog.count", len(contracts["catalog"]["tables"]) == 89, f"catalog {len(contracts['catalog']['tables'])}")
    for name in names:
        checker.check(f"{label}.{name}.present", name in tables, f"{name} missing")
        rows = tables.get(name) or []
        keys = contracts["keys"]["tables"][name]["primary_key"]
        seen = set()
        unique = True
        allowed = {col["name"] for col in contracts["columns"]["tables"][name]}
        schema_ok = True
        for row in rows:
            identity = tuple(row.get(key) for key in keys)
            if identity in seen:
                unique = False
            seen.add(identity)
            if set(row) - allowed:
                schema_ok = False
        checker.check(f"{label}.{name}.pk", unique, f"{name} duplicate primary keys")
        checker.check(f"{label}.{name}.schema", schema_ok, f"{name} unexpected columns")


def validate_integration(checker: Checker, tables: dict, bronze: list[dict]) -> None:
    events = {row["source_event_id"]: row for row in tables["activity_event"]}
    attrs = tables["activity_attribution"]

    def kinds(event_id: str) -> set[str]:
        key = events[event_id]["activity_event_id"]
        return {row["attribution_kind"] for row in attrs if row["activity_event_id"] == key}

    checker.check("integration.attr.before", "indirect_model" in kinds("evt-before"), str(kinds("evt-before")))
    checker.check("integration.attr.effective", "indirect_model" in kinds("evt-effective"), str(kinds("evt-effective")))
    checker.check("integration.attr.late", "missing_historical_binding" in kinds("evt-late"), str(kinds("evt-late")))
    checker.check("integration.attr.older_late_event", "indirect_model" in kinds("evt-older-late") or "missing_historical_binding" in kinds("evt-older-late"), str(kinds("evt-older-late")))
    checker.check("integration.attr.change_before", "indirect_model" in kinds("evt-change-before"), str(kinds("evt-change-before")))
    checker.check("integration.attr.change_after", "indirect_model" in kinds("evt-change-after"), str(kinds("evt-change-after")))
    checker.check("integration.attr.cross", "indirect_model" in kinds("evt-cross"), str(kinds("evt-cross")))
    before_targets = {row["target_artifact_id"] for row in attrs if row["activity_event_id"] == events["evt-change-before"]["activity_event_id"] and row["attribution_kind"] == "indirect_model"}
    after_targets = {row["target_artifact_id"] for row in attrs if row["activity_event_id"] == events["evt-change-after"]["activity_event_id"] and row["attribution_kind"] == "indirect_model"}
    checker.check("integration.attr.change_models", before_targets != after_targets, f"{before_targets} vs {after_targets}")

    capacity = {str(row["interval_start_at"])[:19]: row for row in tables["capacity_utilization_observation"]}
    zero = next(row for row in tables["capacity_utilization_observation"] if row.get("utilization_pct") == 0 and row.get("telemetry_observed") is True)
    missing = next(row for row in tables["capacity_utilization_observation"] if row.get("telemetry_observed") is False)
    throttled = next(row for row in tables["capacity_utilization_observation"] if (row.get("delayed_operations") or 0) > 0)
    checker.check("integration.capacity.zero_util", zero.get("completeness_status") == "complete" and zero.get("delayed_operations") == 0, str(zero))
    checker.check("integration.capacity.missing", missing.get("utilization_pct") is None and missing.get("completeness_status") == "missing", str(missing))
    checker.check("integration.capacity.throttled", throttled.get("throttling_classification") == "throttled", str(throttled))
    checker.check("integration.capacity.cu_seconds_absent", all(row.get("consumed_capacity_unit_seconds") is None for row in tables["capacity_utilization_observation"]), "CU-seconds fabricated")
    checker.check("integration.capacity.duration", all(row.get("observation_duration_seconds") == 3600 for row in tables["capacity_utilization_observation"]), "duration")

    incidents = tables["incident_observation"]
    checker.check("integration.incident.history", len(incidents) >= 4, str(len(incidents)))
    checker.check("integration.incident.reopen", any(row.get("reopened") for row in incidents), "reopen missing")
    checker.check("integration.incident.unknown", any(row.get("normalized_status") == "unknown" for row in incidents), "unknown status missing")
    checker.check("integration.incident.severity_change", {row.get("severity") for row in incidents if row.get("incident_id") == "INC-INT-1"} >= {1, 2}, "severity change missing")
    completeness_status = [row for row in tables["completeness_record"] if row.get("scope_kind") == "incident" and "|" in str(row.get("scope_key"))]
    checker.check("integration.incident.completeness_not_status", completeness_status == [], "incident status still stored on completeness")

    plans = tables["principal_service_plan_observation"]
    checker.check("integration.plans.disabled", any(row.get("plan_state") == "disabled" for row in plans), "disabled plan missing")
    checker.check("integration.plans.enabled", any(row.get("plan_state") == "enabled" for row in plans), "enabled plan missing")
    checker.check("integration.plans.unknown", any(row.get("plan_state") == "unknown" for row in plans), "unknown entitlement missing")
    checker.check("integration.sku.plans", len(tables["license_service_plan"]) == 2, str(len(tables["license_service_plan"])))
    origins = {(row.get("principal_id"), row.get("assignment_source")) for row in tables["user_license_assignment"]}
    checker.check("integration.license.origins", len({source for _, source in origins}) >= 2, str(origins))

    temporal = tables["observation_temporal_evidence"]
    checker.check("integration.temporal.authoritative", all(row.get("authoritative") is True for row in temporal), "temporal authority")
    checker.check("integration.temporal.count", len(temporal) == len(bronze), f"{len(temporal)} vs {len(bronze)}")
    checker.check("integration.compat.rows", len(tables["legacy_silver_compat_map"]) >= 30, str(len(tables["legacy_silver_compat_map"])))

    bronze_events = set()
    for item in bronze:
        payload = item["payload"]
        if item["observation"].get("source_id") == "powerbi.activity_events" and isinstance(payload, dict):
            for event in payload.get("activityEventEntities") or []:
                bronze_events.add(event.get("Id"))
    checker.check("integration.activity.ids", bronze_events == set(events), f"{sorted(bronze_events)} vs {sorted(events)}")
    for event_id in bronze_events:
        checker.check(f"integration.activity.key.{event_id}", events[event_id]["activity_event_id"] == independent_key("activity_event", TENANT, event_id), "canonical identity")


def validate_historical(checker: Checker, tables: dict, bronze: list[dict]) -> None:
    refresh_ids = set()
    activity_ids = set()
    license_rows = 0
    capacity_rows = 0
    missing_capacity = 0
    for item in bronze:
        source = item["observation"].get("source_id")
        payload = item["payload"]
        if source == "powerbi.refresh_history" and isinstance(payload, dict):
            request = ((item["observation"].get("request") or {}).get("sanitized_url") or "")
            for row in payload.get("value") or []:
                refresh_ids.add(row.get("requestId"))
        if source == "powerbi.activity_events" and isinstance(payload, dict):
            for event in payload.get("activityEventEntities") or []:
                activity_ids.add(event.get("Id"))
        if source == "graph.license_details" and isinstance(payload, dict):
            license_rows += len(payload.get("value") or [])
        if source == "supplementary.capacity_performance" and isinstance(payload, dict):
            for row in payload.get("records") or []:
                capacity_rows += 1
                if row.get("telemetry_observed") is False:
                    missing_capacity += 1
    silver_refresh = {row.get("request_id") for row in tables["refresh_event"]}
    silver_activity = {row.get("source_event_id") for row in tables["activity_event"]}
    checker.check("historical.refresh.ids", refresh_ids <= silver_refresh, f"bronze {len(refresh_ids)} silver {len(silver_refresh)}")
    checker.check("historical.activity.ids", activity_ids == silver_activity, f"bronze {len(activity_ids)} silver {len(silver_activity)}")
    checker.check("historical.refresh.count", len(tables["refresh_event"]) == 2881, str(len(tables["refresh_event"])))
    checker.check("historical.capacity.count", len(tables["capacity_utilization_observation"]) == capacity_rows, f"{len(tables['capacity_utilization_observation'])} vs {capacity_rows}")
    checker.check("historical.capacity.missing", sum(1 for row in tables["capacity_utilization_observation"] if row.get("telemetry_observed") is False) == missing_capacity, "missing telemetry")
    checker.check("historical.capacity.missing_not_zero", all(row.get("utilization_pct") is None for row in tables["capacity_utilization_observation"] if row.get("telemetry_observed") is False), "missing treated as zero")
    checker.check("historical.license.rows", len(tables["user_license_assignment"]) == license_rows, f"{len(tables['user_license_assignment'])} vs {license_rows}")
    checker.check("historical.license.source", all(row.get("assignment_source") == "legacy_license_details" for row in tables["user_license_assignment"]), "license source")
    checker.check("historical.incidents", len(tables["incident"]) == 20 and len(tables["incident_observation"]) == 20, "incident history")
    checker.check("historical.temporal", len(tables["observation_temporal_evidence"]) == len(bronze), "temporal coverage")
    checker.check("historical.no_definitions", len(tables.get("model_expression") or []) == 0, "historical definitions unexpectedly present")
    checker.check("historical.access", len(tables.get("workspace_role_assignment") or []) > 0, "historical access missing")
    checker.check("historical.capacity.zero_throttle_not_missing", all(row.get("telemetry_observed") is True for row in tables["capacity_utilization_observation"] if row.get("delayed_operations") == 0), "zero throttling treated as missing")
    workspaces = {row["workspace_key"] for row in tables["workspace"]}
    checker.check("historical.ri.workspace_roles", all(row.get("workspace_key") in workspaces for row in tables["workspace_role_assignment"]), "role workspace missing")
    events = {row["activity_event_id"] for row in tables["activity_event"]}
    checker.check("historical.ri.attribution", all(row.get("activity_event_id") in events for row in tables["activity_attribution"]), "attribution event missing")
    incidents = {row["incident_id"] for row in tables["incident"]}
    checker.check("historical.ri.incident_obs", all(row.get("incident_id") in incidents for row in tables["incident_observation"]), "incident observation missing identity")
    temporal_ids = {row["source_observation_id"] for row in tables["observation_temporal_evidence"]}
    checker.check("historical.ri.temporal", len(temporal_ids) == len(tables["observation_temporal_evidence"]), "temporal observation association")


def validate_metadata(checker: Checker, tables: dict) -> None:
    events = [row for row in tables["activity_event"] if row.get("operation_name") == "ViewReport"]
    attrs = tables["activity_attribution"]
    missing = 0
    for event in events:
        kinds = {row["attribution_kind"] for row in attrs if row["activity_event_id"] == event["activity_event_id"]}
        if "missing_historical_binding" in kinds:
            missing += 1
    checker.check("metadata.attr.unresolved", missing == 3, str(missing))
    checker.check("metadata.bindings.no_effective", all(row.get("effective_start_at") is None for row in tables["report_model_binding"]), "unexpected effective time")
    checker.check("metadata.expressions", len(tables.get("model_expression") or []) == 248, str(len(tables.get("model_expression") or [])))
    checker.check("metadata.unresolved_refs", len(tables.get("unresolved_reference") or []) == 8, str(len(tables.get("unresolved_reference") or [])))


def main() -> int:
    checker = Checker()
    integration = load_runtime(ROOT / "runtime" / "de06f-integration-silver", "kinfield-silver-integration-validation-1")
    operational = load_runtime(ROOT / "runtime" / "de06f-operational-silver", "kinfield-silver-operational-validation-1")
    metadata = load_runtime(ROOT / "runtime" / "de06f-metadata-silver", "kinfield-metadata-acquisition-1")
    historical = load_runtime(ROOT / "runtime" / "de06f-historical-silver", "kinfield-evidence-4")
    validate_tables(checker, integration, "integration")
    validate_tables(checker, operational, "operational")
    validate_tables(checker, metadata, "metadata")
    validate_tables(checker, historical, "historical")
    validate_integration(checker, integration, bronze_payloads(ROOT / "runtime" / "de06f-integration-bronze"))
    validate_historical(checker, historical, bronze_payloads(Path(r"C:\Users\Niki2\AppData\Local\Temp\de06e-baseline-runtime")))
    validate_metadata(checker, metadata)
    failed = [item for item in checker.checks if not item["ok"]]
    result = {"ok": not failed, "checks": len(checker.checks), "failed": failed, "results": checker.checks}
    out = ROOT / "docs" / "engineering" / "de06f-evidence" / "independent-validation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": result["ok"], "checks": result["checks"], "failed": len(failed)}, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
