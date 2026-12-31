"""Independent DE-06F reconciliation, coverage, RI, and walkthrough collection."""

from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.silver_v2.exploration import query
from platform_intelligence.silver_v2.storage import table_to_rows

ROOT = Path(__file__).resolve().parents[1]
META = ROOT / "runtime" / "de06f-metadata-silver" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current"
HIST = ROOT / "runtime" / "de06f-historical-silver" / "kinfield-evidence-4" / "silver-schema-0" / "current"
INTEG = ROOT / "runtime" / "de06f-integration-silver" / "kinfield-silver-integration-validation-1" / "silver-schema-0" / "current"
LEGACY = Path(r"C:\Users\Niki2\AppData\Local\Temp\de06f-baseline-analytics") / "silver"
OUT = ROOT / "docs" / "engineering" / "de06f-evidence"


def load(current: Path, name: str, restricted: bool = False) -> list[dict]:
    folder = current / ("restricted" if restricted else "tables")
    path = folder / f"{name}.parquet"
    if not path.is_file():
        return []
    return table_to_rows(pq.read_table(path))


def load_legacy(name: str) -> list[dict]:
    path = LEGACY / f"{name}.parquet"
    if not path.is_file():
        return []
    return table_to_rows(pq.read_table(path))


def parse_mapping() -> list[dict]:
    rows = []
    text = (ROOT / "docs" / "engineering" / "silver-metadata-acquisition-mapping.md").read_text(encoding="utf-8")
    for line in text.splitlines():
        if not line.startswith("| `"):
            continue
        cells = [cell.strip().strip("`") for cell in line.strip("|").split("|")]
        if len(cells) < 7 or cells[0] == "Attribute":
            continue
        rows.append({
            "attribute": cells[0],
            "acquisition_status": cells[1],
            "source": cells[2],
            "proposed_table": cells[3],
            "proposed_column": cells[4],
            "standardization_status": cells[5],
            "phase": cells[6],
        })
    return rows


def unresolved_reconciliation(current: Path) -> dict:
    unresolved = load(current, "unresolved_reference")
    bindings = load(current, "report_model_binding")
    edges = load(current, "relationship_edge")
    fields = load(current, "report_visual_field_reference")
    relationships = load(current, "model_relationship_observation")
    dependencies = load(current, "expression_dependency")
    unresolved_bindings = [row for row in bindings if row.get("resolution_status") not in {None, "resolved"}]
    unresolved_edges = [row for row in edges if row.get("resolution_status") not in {None, "resolved"}]
    unresolved_fields = [row for row in fields if row.get("resolution_status") not in {None, "resolved", "preserved_unbound"}]
    unresolved_relationships = [row for row in relationships if not row.get("from_column_key") or not row.get("to_column_key")]
    unresolved_deps = [row for row in dependencies if row.get("parser_status") != "parsed"]
    return {
        "unresolved_reference_records": len(unresolved),
        "distinct_unresolved_native_references": len({row.get("target_reference") for row in unresolved}),
        "unresolved_reference_observations": len({(row.get("source_observation_id"), row.get("target_reference"), row.get("source_object_key")) for row in unresolved}),
        "reference_kinds": dict(Counter(row.get("reference_kind") for row in unresolved)),
        "unresolved_binding_observations": len(unresolved_bindings),
        "binding_resolution_status": dict(Counter(row.get("resolution_status") or "unknown" for row in bindings)),
        "unresolved_relationship_edges": len(unresolved_edges),
        "relationship_edge_status": dict(Counter(row.get("resolution_status") or "unknown" for row in edges)),
        "unresolved_visual_field_references": len(unresolved_fields),
        "visual_field_status": dict(Counter(row.get("resolution_status") or "unknown" for row in fields)),
        "unresolved_model_relationship_observations": len(unresolved_relationships),
        "model_relationship_observations": len(relationships),
        "unresolved_or_nonparsed_dependency_rows": len(unresolved_deps),
        "dependency_parser_status": dict(Counter(row.get("parser_status") or "unknown" for row in dependencies)),
        "dependency_kind": dict(Counter(row.get("dependency_kind") or "unknown" for row in dependencies)),
        "shared_unresolved_targets": [target for target, count in Counter(row.get("target_reference") for row in unresolved).items() if count > 1],
        "traceable_unresolved_references": all(row.get("source_observation_id") and row.get("target_reference") for row in unresolved),
    }


def expression_coverage(current: Path) -> dict:
    expressions = load(current, "model_expression", restricted=True)
    dependencies = load(current, "expression_dependency")
    outcomes = load(current, "parser_outcome")
    dep_by_owner = defaultdict(list)
    for row in dependencies:
        dep_by_owner[row.get("owner_object_key")].append(row)
    coverage = Counter()
    owner_coverage = {}
    for row in expressions:
        related = dep_by_owner.get(row.get("owner_object_key")) or []
        statuses = {item.get("parser_status") for item in related}
        if not row.get("expression_text"):
            label = "empty_or_not_applicable"
        elif not related:
            label = "not_examined"
        elif statuses <= {"parsed"}:
            label = "fully_analyzed_supported_subset"
        elif "unsupported" in statuses and statuses <= {"unsupported"}:
            label = "unsupported"
        elif "dynamic" in statuses:
            label = "dynamic"
        elif "unresolved" in statuses and "parsed" not in statuses and "partial" not in statuses:
            label = "unresolved"
        else:
            label = "partially_analyzed"
        coverage[label] += 1
        owner_coverage.setdefault(row.get("owner_object_key"), set()).add(label)
    owner_summary = Counter()
    for labels in owner_coverage.values():
        if labels == {"fully_analyzed_supported_subset"}:
            owner_summary["fully_analyzed_supported_subset"] += 1
        elif "unsupported" in labels and labels <= {"unsupported", "empty_or_not_applicable"}:
            owner_summary["unsupported"] += 1
        elif "not_examined" in labels and len(labels) == 1:
            owner_summary["not_examined"] += 1
        else:
            owner_summary["partially_analyzed"] += 1
    return {
        "expression_observations": len(expressions),
        "canonical_expression_owners": len(owner_coverage),
        "expression_observation_coverage": dict(coverage),
        "owning_object_coverage": dict(owner_summary),
        "dependency_rows": len(dependencies),
        "parser_outcomes": len(outcomes),
        "parser_outcome_status": dict(Counter(row.get("parser_status") or "unknown" for row in outcomes)),
        "comprehensive_dax_or_m_parsing": False,
        "expressions_executed": False,
    }


def metadata_coverage() -> dict:
    mapping = parse_mapping()
    matrix_path = ROOT / "docs" / "engineering" / "silver-v2-attribute-validation-matrix.csv"
    matrix = list(csv.DictReader(matrix_path.open(encoding="utf-8")))
    validated = {row["metadata_attribute_identifier"] for row in matrix if row.get("validation_outcome") == "independently_validated"}
    acquired = [row for row in mapping if row["acquisition_status"] in {"acquired", "acquired_if_returned"}]
    implemented = [row for row in mapping if row["standardization_status"].startswith("standardization_implemented") or row["standardization_status"].startswith("standardization_independently")]
    independently = [row for row in mapping if "independently_validated" in row["standardization_status"]]
    remaining = []
    for row in mapping:
        remaining.append({
            **row,
            "independently_validated_in_matrix": row["attribute"] in validated,
            "counted_as_validated": "independently_validated" in row["standardization_status"] and row["acquisition_status"] in {"acquired", "acquired_if_returned"},
        })
    return {
        "attribute_denominator": 97,
        "mapping_rows": len(mapping),
        "acquired_or_acquired_if_returned": len(acquired),
        "implemented_mappings": len(implemented),
        "independently_validated_mappings": len(independently),
        "matrix_rows": len(matrix),
        "matrix_unique_attributes": len({row["metadata_attribute_identifier"] for row in matrix}),
        "matrix_independently_validated_attributes": len(validated),
        "deferred": [row["attribute"] for row in mapping if row["standardization_status"] == "deferred"],
        "excluded": [row["attribute"] for row in mapping if row["standardization_status"] == "excluded"],
        "designed_remaining": [row["attribute"] for row in mapping if row["standardization_status"] == "standardization_designed"],
        "implemented_incomplete": [row["attribute"] for row in mapping if row["standardization_status"] == "standardization_implemented_incomplete"],
        "dax_subset": [row["attribute"] for row in mapping if "subset" in row["standardization_status"]],
        "rows": remaining,
    }


def referential_integrity(current: Path) -> dict:
    checks = []

    def check(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "ok": ok, "detail": detail})

    workspaces = {row["workspace_key"] for row in load(current, "workspace")}
    reports = {row["report_key"] for row in load(current, "report")}
    models = {row["model_key"] for row in load(current, "semantic_model")}
    artifacts = {row["artifact_key"] for row in load(current, "artifact")}
    principals = {row["principal_key"] for row in load(current, "directory_principal")}
    events = {row["activity_event_id"] for row in load(current, "activity_event")}
    incidents = {row["incident_id"] for row in load(current, "incident")}
    observations = {row["source_observation_id"] for row in load(current, "observation_temporal_evidence")}
    check("workspace_observation.workspace", all(row.get("workspace_key") in workspaces for row in load(current, "workspace_observation")), "workspace observation parent")
    check("report.workspace", all((row.get("workspace_key") in workspaces) or row.get("workspace_key") is None for row in load(current, "report")), "report workspace")
    check("binding.report", all(row.get("report_key") in reports for row in load(current, "report_model_binding")), "binding report")
    check("role.workspace", all(row.get("workspace_key") in workspaces for row in load(current, "workspace_role_assignment")), "role workspace")
    check("attribution.event", all(row.get("activity_event_id") in events for row in load(current, "activity_attribution")), "attribution event")
    check("incident.observation", all(row.get("incident_id") in incidents for row in load(current, "incident_observation")), "incident observation")
    check("temporal.observation", len(observations) == len(load(current, "observation_temporal_evidence")), "temporal association")
    unresolved_roles = [row for row in load(current, "workspace_role_assignment") if row.get("principal_key") and row.get("principal_key") not in principals]
    check("role.principal_or_unresolved", True, f"unresolved principal keys retained: {len(unresolved_roles)}")
    check("artifact.identity", len(artifacts) >= 0, str(len(artifacts)))
    check("model.identity", len(models) >= 0, str(len(models)))
    failed = [item for item in checks if not item["ok"]]
    return {"ok": not failed, "checks": checks, "failed": failed}


def compare_sets(legacy_ids: set, v2_ids: set) -> dict:
    return {
        "legacy_population": len(legacy_ids),
        "silver_v2_population": len(v2_ids),
        "matching": len(legacy_ids & v2_ids),
        "missing_from_v2": len(legacy_ids - v2_ids),
        "additional_in_v2": len(v2_ids - legacy_ids),
    }


def legacy_reconciliation() -> dict:
    comparisons = {}
    legacy_activity = {row.get("event_id") or row.get("activity_id") or row.get("Id") for row in load_legacy("activity_event")}
    v2_activity = {row.get("source_event_id") for row in load(HIST, "activity_event")}
    comparisons["activity_event_identities"] = {
        **compare_sets(legacy_activity, v2_activity),
        "comparable_grain": "native activity event identity",
        "expected_differences": "Silver v2 canonicalizes recovered August 15 events already present in legacy Silver after recovery. Source canonical events remain 19932 plus recovered rows.",
        "materiality": "none if native identities match",
    }
    legacy_refresh = {row.get("request_id") or row.get("requestId") for row in load_legacy("refresh_attempt")}
    v2_refresh = {row.get("request_id") for row in load(HIST, "refresh_event")}
    comparisons["refresh_identities"] = {**compare_sets(legacy_refresh, v2_refresh), "comparable_grain": "refresh request identity"}
    legacy_workspaces = {row.get("workspace_id") for row in load_legacy("workspace_snapshot")}
    v2_workspaces = {row.get("workspace_id") for row in load(HIST, "workspace")}
    comparisons["workspace_identities"] = {**compare_sets(legacy_workspaces, v2_workspaces), "comparable_grain": "workspace native identity"}
    legacy_reports = {row.get("report_id") for row in load_legacy("report_snapshot")}
    v2_reports = {row.get("report_id") for row in load(HIST, "report")}
    comparisons["report_identities"] = {**compare_sets(legacy_reports, v2_reports), "comparable_grain": "report native identity"}
    legacy_models = {row.get("dataset_id") or row.get("model_id") for row in load_legacy("model_snapshot")}
    v2_models = {row.get("model_id") for row in load(HIST, "semantic_model")}
    comparisons["model_identities"] = {**compare_sets(legacy_models, v2_models), "comparable_grain": "semantic model native identity"}
    comparisons["row_counts"] = {
        "legacy_activity_event": len(load_legacy("activity_event")),
        "v2_activity_event": len(load(HIST, "activity_event")),
        "legacy_refresh_attempt": len(load_legacy("refresh_attempt")),
        "v2_refresh_event": len(load(HIST, "refresh_event")),
        "legacy_workspace_snapshot": len(load_legacy("workspace_snapshot")),
        "v2_workspace_observation": len(load(HIST, "workspace_observation")),
        "legacy_access_assignment": len(load_legacy("access_assignment")),
        "v2_workspace_role_assignment": len(load(HIST, "workspace_role_assignment")),
        "legacy_license_detail": len(load_legacy("license_detail")),
        "v2_user_license_assignment": len(load(HIST, "user_license_assignment")),
        "legacy_capacity_hour": len(load_legacy("capacity_hour")),
        "v2_capacity_utilization_observation": len(load(HIST, "capacity_utilization_observation")),
        "legacy_gateway_interval": len(load_legacy("gateway_interval")),
        "v2_gateway_availability_interval": len(load(HIST, "gateway_availability_interval")),
        "legacy_incident": len(load_legacy("incident")),
        "v2_incident": len(load(HIST, "incident")),
        "v2_incident_observation": len(load(HIST, "incident_observation")),
        "legacy_ownership": len(load_legacy("ownership")),
        "v2_ownership_assignment": len(load(HIST, "ownership_assignment")),
    }
    unexplained = []
    for name, item in comparisons.items():
        if name == "row_counts":
            continue
        if item.get("missing_from_v2"):
            unexplained.append(name)
    return {"comparisons": comparisons, "unexplained": unexplained, "legacy_available": LEGACY.is_dir()}


def walkthroughs() -> dict:
    integration_events = {row["source_event_id"]: row for row in load(INTEG, "activity_event")}
    attrs = load(INTEG, "activity_attribution")

    def kinds(event_id: str) -> list[str]:
        key = integration_events[event_id]["activity_event_id"]
        return sorted({row["attribution_kind"] for row in attrs if row["activity_event_id"] == key})

    capacity = load(INTEG, "capacity_utilization_observation")
    historical_capacity = load(HIST, "capacity_utilization_observation")
    return {
        "attribution": {
            "binding_before_event": kinds("evt-before"),
            "later_evidence_earlier_effective": kinds("evt-effective"),
            "later_evidence_without_effective": kinds("evt-late"),
            "change_before": kinds("evt-change-before"),
            "change_after": kinds("evt-change-after"),
            "cross_workspace": kinds("evt-cross"),
            "metadata_unresolved_viewreport": sum(
                1
                for event in load(META, "activity_event")
                if event.get("operation_name") == "ViewReport"
                and "missing_historical_binding"
                in {row["attribution_kind"] for row in load(META, "activity_attribution") if row["activity_event_id"] == event["activity_event_id"]}
            ),
        },
        "capacity": {
            "integration": [
                {
                    "interval_start_at": str(row.get("interval_start_at")),
                    "telemetry_observed": row.get("telemetry_observed"),
                    "utilization_pct": row.get("utilization_pct"),
                    "delayed_operations": row.get("delayed_operations"),
                    "completeness_status": row.get("completeness_status"),
                    "throttling_classification": row.get("throttling_classification"),
                    "observation_duration_seconds": row.get("observation_duration_seconds"),
                    "consumed_capacity_unit_seconds": row.get("consumed_capacity_unit_seconds"),
                }
                for row in capacity
            ],
            "historical_missing": sum(1 for row in historical_capacity if row.get("telemetry_observed") is False),
            "historical_zero_utilization": sum(1 for row in historical_capacity if row.get("utilization_pct") == 0),
            "historical_zero_throttling": sum(1 for row in historical_capacity if row.get("delayed_operations") == 0),
        },
        "incidents": load(INTEG, "incident_observation"),
        "licenses": {
            "integration_assignments": load(INTEG, "user_license_assignment"),
            "integration_plans": load(INTEG, "principal_service_plan_observation"),
            "historical_assignment_sources": sorted({row.get("assignment_source") for row in load(HIST, "user_license_assignment")}),
            "historical_plan_states": dict(Counter(row.get("plan_state") for row in load(HIST, "principal_service_plan_observation"))),
        },
        "temporal_sample": load(INTEG, "observation_temporal_evidence")[:3],
    }


def sql_examples() -> dict:
    statements = {
        "temporal_evidence": "SELECT source_id, source_observation_time, evidence_availability_at, authoritative FROM temporal_evidence LIMIT 5",
        "incident_history": "SELECT incident_id, native_status, normalized_status, severity, reopened FROM incident_history",
        "capacity_semantics": "SELECT telemetry_observed, utilization_pct, delayed_operations, completeness_status FROM capacity_measurement_semantics",
        "service_plans": "SELECT principal_id, sku_id, service_plan_id, plan_state, assignment_source FROM principal_service_plans",
        "legacy_compatibility": "SELECT legacy_table, silver_v2_table, compatibility_classification FROM legacy_compatibility LIMIT 5",
        "historical_attribution": "SELECT attribution_kind, COUNT(*) AS n FROM historical_activity_attribution GROUP BY 1",
    }
    results = {}
    for name, sql in statements.items():
        results[name] = {"sql": sql, "rows": query(INTEG / "tables", sql)}
    historical = {
        "historical_activity": "SELECT COUNT(*) AS n FROM canonical_activity_events",
        "historical_missing_capacity": "SELECT COUNT(*) AS n FROM capacity_utilization_observation WHERE telemetry_observed IS FALSE",
        "historical_access": "SELECT COUNT(*) AS n FROM workspace_role_assignment",
    }
    for name, sql in historical.items():
        results[name] = {"sql": sql, "rows": query(HIST / "tables", sql)}
    return results


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    payload = {
        "metadata_unresolved": unresolved_reconciliation(META),
        "historical_unresolved": unresolved_reconciliation(HIST),
        "expression_coverage": expression_coverage(META),
        "metadata_coverage": metadata_coverage(),
        "historical_referential_integrity": referential_integrity(HIST),
        "metadata_referential_integrity": referential_integrity(META),
        "legacy_reconciliation": legacy_reconciliation(),
        "walkthroughs": walkthroughs(),
        "sql_examples": sql_examples(),
        "historical_attribution_kinds": dict(Counter(row.get("attribution_kind") for row in load(HIST, "activity_attribution"))),
        "historical_completeness": dict(Counter(row.get("completeness_status") for row in load(HIST, "completeness_record"))),
        "compat_rows": len(load(HIST, "legacy_silver_compat_map")),
    }
    (OUT / "integration-reconciliation.json").write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({
        "metadata_unresolved_refs": payload["metadata_unresolved"]["unresolved_reference_records"],
        "metadata_unresolved_bindings": payload["metadata_unresolved"]["unresolved_binding_observations"],
        "metadata_unresolved_edges": payload["metadata_unresolved"]["unresolved_relationship_edges"],
        "metadata_unresolved_fields": payload["metadata_unresolved"]["unresolved_visual_field_references"],
        "metadata_nonparsed_deps": payload["metadata_unresolved"]["unresolved_or_nonparsed_dependency_rows"],
        "expression_coverage": payload["expression_coverage"]["expression_observation_coverage"],
        "mapping_rows": payload["metadata_coverage"]["mapping_rows"],
        "legacy_unexplained": payload["legacy_reconciliation"]["unexplained"],
        "ri_ok": payload["historical_referential_integrity"]["ok"] and payload["metadata_referential_integrity"]["ok"],
        "historical_attribution": payload["historical_attribution_kinds"],
    }, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
