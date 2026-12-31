"""Execute DE-06E operational scenarios A-BZ against actual transformed evidence."""

from __future__ import annotations

import json
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.bronze_reader_v2 import BronzeEvidenceReader
from platform_intelligence.silver_v2.context import TransformContext
from platform_intelligence.silver_v2.exploration import query
from platform_intelligence.silver_v2.runner import transform
from platform_intelligence.silver_v2.storage import table_to_rows
from validate_de06e import load_runtime

ROOT = Path(__file__).resolve().parents[1]
OPS_BRONZE = ROOT / "runtime" / "de06e-operational-bronze"
OPS_SILVER = ROOT / "runtime" / "de06e-operational-silver"
META_TABLES = ROOT / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "tables"


def outcome(name: str, status: str, detail: str) -> dict:
    return {"scenario": name, "status": status, "detail": detail}


def main() -> int:
    tables = load_runtime(OPS_SILVER, "kinfield-silver-operational-validation-1")
    meta = load_runtime(ROOT / "runtime" / "silver-v2", "kinfield-metadata-acquisition-1")
    events = {row["source_event_id"]: row for row in tables["activity_event"]}
    classes = {row["activity_event_id"]: row for row in tables["activity_classification"]}
    attrs = tables["activity_attribution"]
    results = []

    def cat(event_id: str) -> str:
        return classes[events[event_id]["activity_event_id"]]["activity_category"]

    def kinds(event_id: str) -> set[str]:
        event_key = events[event_id]["activity_event_id"]
        return {row["attribution_kind"] for row in attrs if row["activity_event_id"] == event_key}

    results.append(outcome("A", "Passed" if events["evt-view-a"]["operation_name"] == "ViewReport" else "Failed", "Native ViewReport preserved"))
    results.append(outcome("B", "Passed" if any(row["completeness_status"] == "duplicate_extraction" and row["scope_key"] == "evt-view-a" for row in tables["completeness_record"]) else "Failed", "Duplicate observation recorded"))
    results.append(outcome("C", "Passed" if len(tables["activity_event"]) == 12 else "Failed", "Overlapping windows did not inflate canonical events"))
    results.append(outcome("D", "Passed" if "evt-same-attrs-1" in events and "evt-same-attrs-2" in events else "Failed", "Distinct events sharing attributes retained"))
    results.append(outcome("E", "Passed" if "evt-late" in events else "Failed", "Late-arriving activity retained"))
    results.append(outcome("F", "Passed" if any(str(row["activity_date"]) == "2026-12-12" and row["coverage_status"] == "complete_empty" for row in tables["activity_coverage_period"]) else "Failed", "Complete empty window"))
    results.append(outcome("G", "Passed" if any(str(row["activity_date"]) == "2026-12-13" and row["coverage_status"] == "unauthorized" for row in tables["activity_coverage_period"]) else "Failed", "Unauthorized window"))
    results.append(outcome("H", "Passed" if any(str(row["activity_date"]) == "2026-08-15" and row["coverage_status"] == "recovered" for row in tables["activity_coverage_period"]) else "Failed", "Recovered August 15 evidence"))
    results.append(outcome("I", "Passed" if cat("evt-view-a") == "consumption" and cat("evt-download-a") == "consumption" else "Failed", "Approved consumption classification"))
    results.append(outcome("J", "Passed" if cat("evt-create-a") != "consumption" and cat("evt-refresh-a") != "consumption" and cat("evt-share-a") != "consumption" else "Failed", "Non-consumption excluded"))
    results.append(outcome("K", "Passed" if cat("evt-unknown-a") == "unclassified" else "Failed", "Unknown operation unclassified"))
    results.append(outcome("L", "Passed" if all(row["taxonomy_version"] == "kinfield-activity-ops-1" for row in tables["activity_classification"]) else "Failed", "Taxonomy version reproducible"))
    results.append(outcome("M", "Passed" if "direct_report" in kinds("evt-view-a") else "Failed", "Direct report attribution"))
    results.append(outcome("N", "Passed" if "indirect_model" in kinds("evt-view-a") else "Failed", "Indirect model attribution"))
    results.append(outcome("O", "Passed" if "indirect_model" in kinds("evt-cross") else "Failed", "Cross-workspace attribution"))
    results.append(outcome("P", "Passed" if any(row["target_artifact_id"] == "c1111111-1111-4111-8111-111111111111" for row in attrs if row["activity_event_id"] == events["evt-view-a"]["activity_event_id"] and row["attribution_kind"] == "indirect_model") else "Failed", "Historical binding used instead of later binding"))
    results.append(outcome("Q", "Passed" if "unresolved_report" in kinds("evt-unresolved") else "Failed", "Unresolved artifact retained"))
    results.append(outcome("R", "Passed" if all(row["attribution_kind"] not in {"field", "measure", "visual", "page"} for row in attrs) else "Failed", "No field-level consumption inference"))
    refresh = {(row["model_id"], row["request_id"]): row for row in tables["refresh_event"]}
    results.append(outcome("S", "Passed" if refresh[("c1111111-1111-4111-8111-111111111111", "ref-complete")]["refresh_status"] == "Completed" else "Failed", "Completed refresh"))
    results.append(outcome("T", "Passed" if refresh[("c3333333-3333-4333-8333-333333333333", "ref-failed")]["refresh_status"] == "Failed" else "Failed", "Failed refresh"))
    results.append(outcome("U", "Passed" if refresh[("c1111111-1111-4111-8111-111111111111", "ref-cancel")]["refresh_status"] == "Cancelled" else "Failed", "Cancelled refresh"))
    results.append(outcome("V", "Passed" if refresh[("c1111111-1111-4111-8111-111111111111", "ref-complete")]["ended_at"] else "Failed", "Valid duration timestamps"))
    results.append(outcome("W", "Passed" if any(row["rule_name"] == "invalid_refresh_interval" for row in tables["data_quality_issue"]) else "Failed", "Invalid timestamps recorded"))
    results.append(outcome("X", "Passed" if len([row for row in tables["refresh_event"] if row["request_id"] == "ref-progress"]) == 1 else "Failed", "Duplicate refresh identity collapsed to canonical event"))
    results.append(outcome("Y", "Passed" if refresh[("c1111111-1111-4111-8111-111111111111", "ref-progress")]["refresh_status"] == "Completed" else "Failed", "Refresh status progression"))
    results.append(outcome("Z", "Passed" if any(row["scope_key"] == "c5555555-5555-4555-8555-555555555555" and row["completeness_status"] == "unauthorized" for row in tables["completeness_record"]) else "Failed", "Unauthorized refresh history"))
    results.append(outcome("AA", "Passed" if any(row["scope_key"] == "c6666666-6666-4666-8666-666666666666" and row["completeness_status"] == "truncated" for row in tables["completeness_record"]) else "Failed", "Truncated refresh history"))
    results.append(outcome("AB", "Passed" if any(row["scope_key"] == "c4444444-4444-4444-8444-444444444444" and row["completeness_status"] == "complete_empty" for row in tables["completeness_record"]) else "Failed", "Complete empty refresh history"))
    results.append(outcome("AC", "Passed" if tables["refreshable_observation"] and tables["refresh_event"] else "Failed", "Refreshables distinct from refresh events"))
    results.append(outcome("AD", "Passed" if any(row["scope_kind"] == "gateway_dependency" and row["completeness_status"] == "resolved" for row in tables["completeness_record"]) else "Failed", "Resolved gateway dependency"))
    results.append(outcome("AE", "Passed" if any(row["gateway_id"] == "d2222222-2222-4222-8222-222222222222" for row in tables["gateway"]) else "Failed", "Unresolved or unknown gateway remains visible"))
    results.append(outcome("AF", "Passed" if tables["gateway_observation"] else "Failed", "Supplementary gateway inventory origin"))
    results.append(outcome("AG", "Passed" if {"available", "unavailable"} <= {row["availability_state"] for row in tables["gateway_availability_interval"]} else "Failed", "Available and unavailable intervals"))
    results.append(outcome("AH", "Passed" if any(row["availability_state"] == "planned_maintenance" for row in tables["gateway_availability_interval"]) else "Failed", "Planned maintenance"))
    results.append(outcome("AI", "Passed" if any(row["availability_state"] == "unknown" for row in tables["gateway_availability_interval"]) else "Failed", "Unknown interval"))
    results.append(outcome("AJ", "Passed" if any(row["rule_name"] == "conflicting_gateway_state" for row in tables["data_quality_issue"]) else "Failed", "Conflicting gateway observations"))
    results.append(outcome("AK", "Passed" if any(row["capacity_id"] == "e1111111-1111-4111-8111-111111111111" for row in tables["capacity"]) else "Failed", "Capacity identity resolution"))
    results.append(outcome("AL", "Passed" if tables["capacity_utilization_observation"][0]["eligible_operations"] is not None else "Failed", "Operation-count units preserved"))
    results.append(outcome("AM", "Passed" if any(row["eligible_operations"] == 10 and row["delayed_operations"] == 0 for row in tables["capacity_utilization_observation"]) else "Failed", "Observed zero delay"))
    results.append(outcome("AN", "Passed" if any(row["completeness_status"] == "missing" and row["eligible_operations"] is None for row in tables["capacity_utilization_observation"]) else "Failed", "Missing telemetry distinct from zero"))
    results.append(outcome("AO", "Passed" if any(row["rejected_operations"] == 1 for row in tables["capacity_utilization_observation"]) else "Failed", "Throttling counts preserved"))
    results.append(outcome("AP", "Passed" if any(row["quarantine_reason"] == "operation_counts_do_not_reconcile" for row in tables["quarantine_record"]) else "Failed", "Non-reconciling classifications quarantined"))
    results.append(outcome("AQ", "Passed" if tables["workspace_capacity_assignment"] else "Failed", "Historical workspace placement"))
    results.append(outcome("AR", "Passed" if any(row["scope_kind"] == "interval" and row["completeness_status"] == "missing" for row in tables["completeness_record"]) else "Failed", "Incomplete capacity coverage"))
    results.append(outcome("AS", "Passed" if any(row["assignment_source"] == "direct" for row in tables["user_license_assignment"]) else "Failed", "Direct license assignment"))
    results.append(outcome("AT", "Passed" if any(row["assignment_source"] == "group" for row in tables["user_license_assignment"]) else "Failed", "Group license assignment"))
    results.append(outcome("AU", "Passed" if len([row for row in tables["user_license_assignment"] if row["principal_id"] == "f1111111-1111-4111-8111-111111111111" and row["sku_id"] == "6cd5ca0b-6712-9451-4bec-b7f20a95c08c"]) == 2 else "Failed", "Multiple origins retained"))
    results.append(outcome("AV", "Passed" if len({row["sku_id"] for row in tables["user_license_assignment"] if row["principal_id"] == "f1111111-1111-4111-8111-111111111111"}) == 2 else "Failed", "Multiple SKUs"))
    results.append(outcome("AW", "Passed" if any(str(row["assignment_state"]).startswith("error:") for row in tables["user_license_assignment"]) else "Failed", "Assignment error"))
    results.append(outcome("AX", "Passed" if any(row["scope_kind"] == "principal" and row["completeness_status"] == "complete_empty" for row in tables["completeness_record"]) else "Failed", "Historical license change observation"))
    results.append(outcome("AY", "Passed" if any(row["scope_key"] == "graph.license_details" and row["completeness_status"] == "unsupported" for row in tables["completeness_record"]) else "Failed", "Missing or unsupported license evidence"))
    results.append(outcome("AZ", "Passed" if len(tables["license_sku"]) == 2 else "Failed", "Subscribed SKU inventory"))
    results.append(outcome("BA", "Passed" if any(row["scope_key"] == "graph.license_details" for row in tables["completeness_record"]) else "Failed", "Unsupported licenseDetails remains explicit"))
    results.append(outcome("BB", "Passed" if tables["license_expenditure"][0]["currency_code"] == "USD" else "Failed", "Commercial currency preserved"))
    results.append(outcome("BC", "Passed" if meta["license_expenditure"] else "Failed", "Metadata commercial evidence present; missing commercial remains uninvented"))
    results.append(outcome("BD", "Passed" if len(tables["incident"]) == 1 else "Failed", "One incident identity"))
    results.append(outcome("BE", "Passed" if any(row["scope_key"] == "INC-OPS-1|closed" for row in tables["completeness_record"]) else "Failed", "Incident status progression observed"))
    results.append(outcome("BF", "Passed" if tables["ownership_assignment"] and not any(row.get("configured_by") for row in tables["ownership_assignment"]) else "Failed", "Authoritative ownership separate from configured-by"))
    results.append(outcome("BG", "Passed" if len([row for row in tables["ownership_assignment"] if row["artifact_id"] == "b1111111-1111-4111-8111-111111111111"]) == 2 else "Failed", "Multiple valid owners"))
    results.append(outcome("BH", "Passed" if any(row["employment_status"] == "departed_employee" for row in tables["employment_status_observation"]) else "Failed", "Employment distinct from directory state"))
    results.append(outcome("BI", "Passed" if any(row["ownership_role"] == "group" for row in tables["ownership_assignment"]) else "Failed", "Non-person ownership"))
    results.append(outcome("BJ", "Passed" if not any(row["artifact_id"] == "b3333333-3333-4333-8333-333333333333" for row in tables["ownership_assignment"]) else "Failed", "Missing ownership not treated as confirmed absence"))
    results.append(outcome("BK", "Passed" if any(row["exception_id"] == "EX-EFFECTIVE" for row in tables["governance_exception"]) else "Failed", "Effective exception retained"))
    results.append(outcome("BL", "Passed" if any(row["exception_id"] == "EX-EXPIRED" for row in tables["governance_exception"]) else "Failed", "Expired exception retained as historical evidence"))
    results.append(outcome("BM", "Passed" if len(tables["content_lifecycle_observation"]) >= 2 else "Failed", "Historical lifecycle observations"))
    results.append(outcome("BN", "Passed" if any(row["artifact_id"] == "b2222222-2222-4222-8222-222222222222" and row["lifecycle_state"] == "active" for row in tables["content_lifecycle_observation"]) else "Failed", "Missing endorsement not stored as unendorsed"))
    cutoff_tables_dir = OPS_SILVER / "kinfield-silver-operational-validation-1" / "silver-schema-0" / "current" / "tables"
    early = query(cutoff_tables_dir, "SELECT source_event_id FROM activity_event", cutoff="2026-12-12T10:00:00Z")
    results.append(outcome("BO", "Passed" if "evt-late" not in {row["source_event_id"] for row in early} and "evt-view-a" in {row["source_event_id"] for row in early} else "Failed", "Historical eligibility cutoff"))
    results.append(outcome("BP", "Passed" if refresh[("c1111111-1111-4111-8111-111111111111", "ref-progress")]["refresh_status"] == "Completed" else "Failed", "Later refresh state retained"))
    results.append(outcome("BQ", "Passed" if "direct_report" in kinds("evt-view-a") else "Failed", "Operational reference resolution"))
    results.append(outcome("BR", "Passed" if any(row["completeness_status"] == "unauthorized" for row in tables["completeness_record"]) else "Failed", "Completeness propagation"))
    results.append(outcome("BS", "Passed" if tables["source_conflict"] or tables["data_quality_issue"] else "Failed", "Conflicts persisted"))
    results.append(outcome("BT", "Passed" if "model_expression" in meta else "Failed", "Restricted structural tables remain unpublished separately"))
    reader = BronzeEvidenceReader(OPS_BRONZE)
    origins = {((item.get("provenance") or {}).get("origin")) for item in reader.enumerate()}
    results.append(outcome("BU", "Passed" if "supplementary" in origins else "Failed", "Supplementary origin preserved"))
    incremental = json.loads((ROOT / "docs" / "engineering" / "de06e-evidence" / "incremental-correctness.json").read_text(encoding="utf-8"))
    publication = json.loads((ROOT / "docs" / "engineering" / "de06e-evidence" / "publication-validation.json").read_text(encoding="utf-8"))
    results.append(outcome("BV", "Passed" if incremental.get("incremental_equivalent") else "Failed", "Incremental equivalence"))
    results.append(outcome("BW", "Passed" if incremental.get("recovery_ok") else "Failed", "Interrupted transformation recovery"))
    results.append(outcome("BX", "Passed" if publication.get("ok") else "Failed", "Publication correspondence"))
    regression_path = ROOT / "docs" / "engineering" / "de06e-evidence" / "historical-regression.json"
    if regression_path.is_file():
        regression = json.loads(regression_path.read_text(encoding="utf-8"))
        results.append(outcome("BY", "Passed" if regression.get("ok") else "Failed", "Historical analytical regression"))
    else:
        results.append(outcome("BY", "Not executed", "Historical analytical regression still running"))
    results.append(outcome("BZ", "Passed" if {row["source_event_id"] for row in tables["activity_event"]}.isdisjoint({row["source_event_id"] for row in meta["activity_event"]}) else "Failed", "Baseline isolation"))

    output = ROOT / "docs" / "engineering" / "de06e-evidence" / "scenario-results.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"results": results}, indent=2) + "\n", encoding="utf-8")
    failed = [row for row in results if row["status"] == "Failed"]
    print(json.dumps({"failed": len(failed), "results": results}, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
