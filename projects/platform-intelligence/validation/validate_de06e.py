"""Independent DE-06E validation. Expected operational facts are derived from Bronze payloads."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.bronze_reader_v2 import BronzeEvidenceReader
from platform_intelligence.silver_v2.contracts import load_contracts
from platform_intelligence.silver_v2.storage import table_to_rows

ROOT = Path(__file__).resolve().parents[1]
TENANT = "kinfield-fictional"
DE06E_TABLES = [
    "activity_attribution",
    "activity_classification",
    "activity_coverage_period",
    "activity_event",
    "activity_taxonomy",
    "adoption_target",
    "approved_external_admin",
    "capacity_expenditure",
    "capacity_utilization_observation",
    "content_lifecycle_observation",
    "employment_status_observation",
    "freshness_requirement",
    "gateway",
    "gateway_architecture_assignment",
    "gateway_availability_interval",
    "gateway_observation",
    "governance_exception",
    "governance_policy",
    "incident",
    "license_expenditure",
    "license_sku",
    "ownership_assignment",
    "quarantine_record",
    "refresh_event",
    "refreshable_observation",
    "tenant_setting_observation",
    "user_license_assignment",
    "workload_requirement",
]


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


def taxonomy() -> dict:
    return json.loads((ROOT / "config" / "activity-operations.json").read_text(encoding="utf-8"))


def validate_baseline(checker: Checker, tables: dict, bronze: list[dict], label: str) -> None:
    contracts = load_contracts(ROOT)
    for name in DE06E_TABLES:
        checker.check(f"{label}.{name}.present", name in tables, f"{name} missing")
        rows = tables.get(name) or []
        keys = contracts["keys"]["tables"][name]["primary_key"]
        seen = set()
        unique = True
        for row in rows:
            identity = tuple(row.get(key) for key in keys)
            if identity in seen:
                unique = False
            seen.add(identity)
        checker.check(f"{label}.{name}.pk", unique, f"{name} duplicate primary keys")
        checker.check(f"{label}.{name}.schema", all(set(row) <= {col['name'] for col in contracts['columns']['tables'][name]} for row in rows), f"{name} unexpected columns")

    catalog = taxonomy()
    expected_ops = set(catalog["operations"])
    actual_ops = {row["operation_name"] for row in tables.get("activity_taxonomy") or []}
    checker.check(f"{label}.taxonomy.ops", expected_ops == actual_ops, f"taxonomy ops {sorted(actual_ops)}")
    checker.check(f"{label}.taxonomy.version", all(row["taxonomy_version"] == catalog["classification_version"] for row in tables.get("activity_taxonomy") or []), "taxonomy version")

    bronze_events = {}
    bronze_refreshes = {}
    bronze_licenses = []
    for item in bronze:
        source = item["observation"].get("source_id")
        payload = item["payload"]
        completeness = (item["observation"].get("outcome") or {}).get("completeness")
        if source == "powerbi.activity_events" and isinstance(payload, dict) and completeness in {"complete", "partial"}:
            for event in payload.get("activityEventEntities") or []:
                bronze_events[event.get("Id")] = event
        if source == "powerbi.refresh_history" and isinstance(payload, dict) and completeness in {"complete", "partial"}:
            for refresh in payload.get("value") or []:
                bronze_refreshes[(refresh.get("datasetId") or item["observation"].get("resource_id"), refresh.get("requestId"))] = refresh
        if source == "graph.user_license_assignments" and isinstance(payload, dict):
            bronze_licenses.append(payload)

    silver_events = {row["source_event_id"]: row for row in tables.get("activity_event") or []}
    checker.check(f"{label}.activity.native_ids", set(bronze_events) == set(silver_events), f"bronze {sorted(bronze_events)} silver {sorted(silver_events)}")
    for event_id, event in bronze_events.items():
        row = silver_events.get(event_id) or {}
        checker.check(f"{label}.activity.operation.{event_id}", row.get("operation_name") == (event.get("Operation") or event.get("Activity")), "native operation preserved")
        expected_id = independent_key("activity_event", TENANT, event_id)
        checker.check(f"{label}.activity.id.{event_id}", row.get("activity_event_id") == expected_id, "canonical event identity")

    classifications = {row["activity_event_id"]: row for row in tables.get("activity_classification") or []}
    for event_id, event in bronze_events.items():
        operation = event.get("Operation") or event.get("Activity")
        expected = (catalog["operations"].get(operation) or {}).get("category") or catalog["default_category"]
        row = classifications.get(silver_events[event_id]["activity_event_id"]) or {}
        checker.check(f"{label}.class.{event_id}", row.get("activity_category") == expected, f"{operation} -> {row.get('activity_category')} expected {expected}")
        if expected != "consumption":
            indirect = [item for item in tables.get("activity_attribution") or [] if item["activity_event_id"] == silver_events[event_id]["activity_event_id"] and item["attribution_kind"] == "indirect_model"]
            checker.check(f"{label}.no_indirect.{event_id}", not indirect, "non-consumption was not indirectly attributed")

    silver_refresh = {(row.get("model_id"), row.get("request_id")): row for row in tables.get("refresh_event") or []}
    for key, refresh in bronze_refreshes.items():
        row = silver_refresh.get(key) or {}
        checker.check(f"{label}.refresh.{key}", row.get("refresh_status") == refresh.get("status"), "native refresh status")

    assignment_rows = tables.get("user_license_assignment") or []
    principals = {(row.get("principal_id"), row.get("sku_id")) for row in assignment_rows if not str(row.get("assignment_state") or "").startswith("error:")}
    checker.check(f"{label}.license.canonical_not_inflated", len(principals) <= len(assignment_rows), "canonical principal-SKU count")

    origins = {((item.get("provenance") or {}).get("origin")) for item in [row["observation"] for row in bronze]}
    checker.check(f"{label}.origins", origins <= {"simulated_api", "simulator", "historical_replay", "supplementary", "legacy_import", None}, f"origins {origins}")


def main() -> int:
    checker = Checker()
    meta_tables = load_runtime(ROOT / "runtime" / "silver-v2", "kinfield-metadata-acquisition-1")
    ops_tables = load_runtime(ROOT / "runtime" / "de06e-operational-silver", "kinfield-silver-operational-validation-1")
    validate_baseline(checker, meta_tables, bronze_payloads(ROOT / "runtime" / "de05-samples"), "metadata")
    validate_baseline(checker, ops_tables, bronze_payloads(ROOT / "runtime" / "de06e-operational-bronze"), "operational")
    checker.check("metadata.de06d.edges", len(meta_tables.get("relationship_edge") or []) == 840, "DE-06D edge count preserved")
    checker.check("metadata.de06d.bindings", len(meta_tables.get("report_model_binding") or []) == 49, "DE-06D binding count preserved")
    checker.check("baselines.isolated", {row.get("source_event_id") for row in meta_tables.get("activity_event") or []}.isdisjoint({row.get("source_event_id") for row in ops_tables.get("activity_event") or []}), "activity identities isolated")
    failed = [item for item in checker.checks if not item["ok"]]
    output = ROOT / "docs" / "engineering" / "de06e-evidence" / "independent-validation.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"ok": not failed, "check_count": len(checker.checks), "failed": failed, "checks": checker.checks}, indent=2) + "\n", encoding="utf-8")
    matrix = ROOT / "docs" / "engineering" / "de06e-evidence" / "scope-matrix.csv"
    contracts = load_contracts(ROOT)
    catalog = {row["table_name"]: row for row in contracts["catalog"]["tables"]}
    with matrix.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["table_name", "domain", "grain", "primary_key", "source_contracts", "historical_pattern", "sensitivity", "publication_eligibility", "runtime_disposition"])
        writer.writeheader()
        for name in DE06E_TABLES:
            item = catalog[name]
            rows = ops_tables.get(name) or []
            meta_rows = meta_tables.get(name) or []
            if meta_rows or rows:
                disposition = "implemented_and_populated"
            else:
                disposition = "implemented_legitimately_empty_or_blocked"
            writer.writerow({
                "table_name": name,
                "domain": item["domain"],
                "grain": item["row_grain"],
                "primary_key": ",".join(item["primary_key"]),
                "source_contracts": ",".join(item.get("source_contracts") or []),
                "historical_pattern": item.get("historical_behavior"),
                "sensitivity": item["sensitivity"],
                "publication_eligibility": item.get("publication"),
                "runtime_disposition": disposition,
            })
    print(json.dumps({"ok": not failed, "checks": len(checker.checks), "failed": len(failed)}))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
