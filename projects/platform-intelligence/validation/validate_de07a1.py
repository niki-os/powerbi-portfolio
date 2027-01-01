"""Independent DE-07A.1 validation. Expected results are authored from Bronze payloads."""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

import duckdb

from platform_intelligence.bronze_reader_v2 import BronzeEvidenceReader

ROOT = Path(__file__).resolve().parents[1]
HIST_BRONZE = Path(r"C:\Users\Niki2\AppData\Local\Temp\de07a1-baseline-runtime")
HIST_SILVER = ROOT / "runtime" / "de07a1-replay-silver" / "kinfield-evidence-4" / "silver-schema-0" / "current" / "tables"
VAL_BRONZE = ROOT / "runtime" / "de07a1-validation-bronze"
VAL_SILVER = ROOT / "runtime" / "de07a1-validation-silver" / "kinfield-silver-de07a1-validation-1" / "silver-schema-0" / "current" / "tables"
LEGACY = Path(r"C:\Users\Niki2\AppData\Local\Temp\de06f-baseline-analytics\silver")
OUT = ROOT / "docs" / "engineering" / "de07a1-evidence"
ASSESSMENTS = [
    ("2026-06-30", "kinfield-assessment-1", "2026-07-01T00:00:00Z"),
    ("2026-07-31", "kinfield-assessment-1", "2026-08-01T00:00:00Z"),
    ("2026-08-31", "kinfield-assessment-1", "2026-09-01T00:00:00Z"),
    ("2026-08-31", "kinfield-assessment-1-restated", "2026-09-16T00:00:00Z"),
    ("2026-09-30", "kinfield-assessment-1", "2026-10-01T00:00:00Z"),
    ("2026-10-31", "kinfield-assessment-1", "2026-11-01T00:00:00Z"),
    ("2026-11-30", "kinfield-assessment-1", "2026-12-01T00:00:00Z"),
    ("2026-12-15", "kinfield-assessment-1", "2026-12-16T00:00:00Z"),
]


def rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    con = duckdb.connect(database=":memory:")
    described = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{path.as_posix()}')").fetchall()
    select_list = []
    for name, dtype, *_ in described:
        if "TIMESTAMP" in str(dtype).upper() or str(dtype).upper() == "DATE":
            select_list.append(f"CAST({name} AS VARCHAR) AS {name}")
        else:
            select_list.append(name)
    relation = con.execute(f"SELECT {', '.join(select_list)} FROM read_parquet('{path.as_posix()}')")
    columns = [item[0] for item in relation.description]
    return [dict(zip(columns, row)) for row in relation.fetchall()]


def payload_records(payload) -> list[dict]:
    if payload is None:
        return []
    if isinstance(payload, list):
        return [row for row in payload if isinstance(row, dict)]
    if isinstance(payload, dict):
        for key in ("records", "value", "items", "data"):
            if isinstance(payload.get(key), list):
                return [row for row in payload[key] if isinstance(row, dict)]
        if isinstance(payload.get("document"), dict):
            document = payload["document"]
            months = document.get("months")
            if isinstance(months, list):
                return [row for row in months if isinstance(row, dict)]
            return [document]
        return [payload]
    return []


def bronze_records(runtime: Path, source_id: str) -> list[dict]:
    reader = BronzeEvidenceReader(runtime)
    found = []
    for observation in reader.enumerate():
        if observation.get("source_id") != source_id:
            continue
        payload_id = (observation.get("response") or {}).get("payload_id")
        completeness = (observation.get("outcome") or {}).get("completeness")
        if not payload_id or completeness not in {"complete", "partial"}:
            continue
        payload = json.loads(reader.get_payload(observation["observation_id"]).decode("utf-8"))
        for record in payload_records(payload):
            found.append({**record, "_observation_id": observation["observation_id"], "_available": (observation.get("timing") or {}).get("evidence_availability_time")})
    return found


def day(value) -> str | None:
    if not value:
        return None
    text = str(value).replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is None:
            return parsed.date().isoformat()
        return parsed.astimezone(__import__("datetime").timezone.utc).date().isoformat()
    except ValueError:
        return str(value)[:10]


def stamp(value) -> str | None:
    if not value:
        return None
    text = str(value).replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=__import__("datetime").timezone.utc)
        return parsed.astimezone(__import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return str(value)


def check(name: str, ok: bool, detail) -> dict:
    return {"name": name, "ok": bool(ok), "detail": detail}


def historical_checks() -> list[dict]:
    checks = []
    ownership_src = bronze_records(HIST_BRONZE, "supplementary.ownership_registry")
    ownership = rows(HIST_SILVER / "ownership_assignment.parquet")
    checks.append(check("ownership.count", len(ownership) == 78 and len(ownership_src) == 78, {"silver": len(ownership), "bronze": len(ownership_src)}))
    src_by_item = defaultdict(list)
    for item in ownership_src:
        src_by_item[item.get("item_id")].append(item)
    mismatches = []
    for row in ownership:
        candidates = [item for item in src_by_item.get(row.get("artifact_id"), []) if item.get("owner_principal_id") == row.get("owner_principal_id") and day(item.get("effective_from")) == day(row.get("effective_from"))]
        if not candidates:
            mismatches.append(row.get("artifact_id"))
            continue
        src = candidates[0]
        if row.get("owner_status") != src.get("owner_status") or row.get("owner_kind") != src.get("owner_kind") or row.get("item_type") != src.get("item_type"):
            mismatches.append(row.get("artifact_id"))
    checks.append(check("ownership.business_values", not mismatches, {"mismatches": mismatches[:10], "status_counts": dict(Counter(row.get("owner_status") for row in ownership)), "multi_owner_items": sum(1 for item_id, group in src_by_item.items() if len({r.get("owner_principal_id") for r in group}) > 1), "effective_to": sum(1 for row in ownership if row.get("effective_to"))}))
    lifecycle_src = bronze_records(HIST_BRONZE, "supplementary.content_lifecycle")
    lifecycle = rows(HIST_SILVER / "content_lifecycle_observation.parquet")
    life_mismatch = []
    src_life = {(item.get("content_id"), item.get("_observation_id")): item for item in lifecycle_src}
    for row in lifecycle:
        src = next((item for item in lifecycle_src if item.get("content_id") == row.get("artifact_id")), None)
        if src is None:
            life_mismatch.append(row.get("artifact_id"))
            continue
        if src.get("created_at") and stamp(src.get("created_at")) != stamp(row.get("created_at")):
            life_mismatch.append(("created", row.get("artifact_id"), src.get("created_at"), row.get("created_at")))
        if src.get("deleted_at") and stamp(src.get("deleted_at")) != stamp(row.get("deleted_at")):
            life_mismatch.append(("deleted", row.get("artifact_id")))
        if src.get("content_type") != row.get("artifact_type"):
            life_mismatch.append(("type", row.get("artifact_id")))
    checks.append(check("lifecycle.timestamps", len(lifecycle) == len(lifecycle_src) and not life_mismatch, {"silver": len(lifecycle), "bronze": len(lifecycle_src), "created": sum(1 for row in lifecycle if row.get("created_at")), "deleted": sum(1 for row in lifecycle if row.get("deleted_at")), "mismatch": life_mismatch[:10]}))
    freshness_src = bronze_records(HIST_BRONZE, "supplementary.freshness_requirements")
    freshness = rows(HIST_SILVER / "freshness_requirement.parquet")
    fresh_mismatch = []
    src_fresh = {item.get("model_id"): item for item in freshness_src}
    for row in freshness:
        src = src_fresh.get(row.get("model_id"))
        if not src:
            fresh_mismatch.append(row.get("model_id"))
            continue
        if bool(row.get("refresh_dependent")) != bool(src.get("refresh_dependent")) and not (row.get("refresh_dependent") is None and src.get("refresh_dependent") is None):
            if row.get("refresh_dependent") != src.get("refresh_dependent"):
                fresh_mismatch.append(row.get("model_id"))
        if src.get("duration_threshold_minutes") is not None and (row.get("duration_threshold_minutes") is None or int(row.get("duration_threshold_minutes")) != int(src.get("duration_threshold_minutes"))):
            fresh_mismatch.append(("duration", row.get("model_id")))
        if src.get("freshness_class") != row.get("freshness_class"):
            fresh_mismatch.append(("class", row.get("model_id")))
    checks.append(check("freshness.requirements", len(freshness) == 28 and not fresh_mismatch, {"rows": len(freshness), "refresh_dependent": dict(Counter(str(row.get("refresh_dependent")) for row in freshness)), "mismatch": fresh_mismatch[:10]}))
    exceptions_src = bronze_records(HIST_BRONZE, "supplementary.governance_exceptions")
    exceptions = rows(HIST_SILVER / "governance_exception.parquet")
    exc_mismatch = [row.get("exception_id") for row in exceptions if not any(src.get("exception_id") == row.get("exception_id") and src.get("exception_type") == row.get("exception_type") and src.get("approval_status") == row.get("approval_status") and day(src.get("effective_from")) == day(row.get("effective_from")) for src in exceptions_src)]
    checks.append(check("exceptions.typed", len(exceptions) == len(exceptions_src) and not exc_mismatch, {"rows": len(exceptions), "types": dict(Counter(row.get("exception_type") for row in exceptions)), "mismatch": exc_mismatch}))
    admins_src = bronze_records(HIST_BRONZE, "supplementary.approved_external_admins")
    admins = rows(HIST_SILVER / "approved_external_admin.parquet")
    admin_mismatch = [row.get("principal_id") for row in admins if not row.get("workspace_id") or not row.get("effective_from")]
    checks.append(check("admins.scope", len(admins) == len(admins_src) and not admin_mismatch, {"rows": len(admins), "mismatch": admin_mismatch}))
    workloads_src = bronze_records(HIST_BRONZE, "supplementary.workload_requirements")
    workloads = rows(HIST_SILVER / "workload_requirement.parquet")
    work_mismatch = [row.get("workspace_id") for row in workloads if not any(src.get("workspace_id") == row.get("workspace_id") and src.get("capacity_placement") == row.get("capacity_placement") and src.get("license_requirement") == row.get("license_requirement") for src in workloads_src)]
    checks.append(check("workload.placement", len(workloads) == 23 and not work_mismatch, {"rows": len(workloads), "placements": dict(Counter(row.get("capacity_placement") for row in workloads)), "mismatch": work_mismatch}))
    cap_src = bronze_records(HIST_BRONZE, "supplementary.capacity_expenditure")
    cap = rows(HIST_SILVER / "capacity_expenditure.parquet")
    lic_src = bronze_records(HIST_BRONZE, "supplementary.license_expenditure")
    lic = rows(HIST_SILVER / "license_expenditure.parquet")
    checks.append(check("expenditure.period_end", all(row.get("period_end") for row in cap) and all(row.get("period_end") for row in lic) and len(cap) == len(cap_src) and len(lic) == len(lic_src), {"capacity": len(cap), "license": len(lic), "capacity_partial": sum(1 for row in cap if day(row.get("period_start")) and day(row.get("period_end")) and day(row.get("period_start"))[:7] == day(row.get("period_end"))[:7] and day(row.get("period_end"))[8:] != "30" and day(row.get("period_end"))[8:] != "31")}))
    permissions_src = bronze_records(HIST_BRONZE, "supplementary.item_permissions")
    permissions = [row for row in rows(HIST_SILVER / "artifact_permission_assignment.parquet") if row.get("evidence_source") == "supplementary.item_permissions"]
    checks.append(check("permissions.effective", len(permissions) == len(permissions_src) and all(row.get("effective_from") for row in permissions), {"silver": len(permissions), "bronze": len(permissions_src)}))
    events = rows(HIST_SILVER / "activity_event.parquet")
    classifications = {row["activity_event_id"]: row for row in rows(HIST_SILVER / "activity_classification.parquet")}
    attribution = rows(HIST_SILVER / "activity_attribution.parquet")
    kinds = dict(Counter(row.get("attribution_kind") for row in attribution))
    consumption = [row for row in events if (classifications.get(row["activity_event_id"]) or {}).get("activity_category") == "consumption"]
    checks.append(check("activity.counts", len(events) == 19997 and len(consumption) == 19953, {"events": len(events), "consumption": len(consumption), "kinds": kinds, "attribution_rows": len(attribution)}))
    model_consumption = [row for row in attribution if row.get("counts_as_consumption") in {True, "true", "True"} and row.get("attribution_kind") in {"event_level_model", "indirect_model", "direct_model"}]
    dup = Counter((row.get("activity_event_id"), row.get("target_artifact_id")) for row in model_consumption)
    checks.append(check("attribution.duplicate_prevention", all(count == 1 for count in dup.values()), {"duplicate_pairs": sum(1 for count in dup.values() if count > 1)}))
    refresh_events = {row["activity_event_id"] for row in events if row.get("operation_name") == "RefreshDataset"}
    refresh_consumption = [row for row in attribution if row.get("activity_event_id") in refresh_events and row.get("counts_as_consumption") in {True, "true", "True"} and row.get("attribution_kind") != "direct_report"]
    checks.append(check("attribution.non_consumption_model", not refresh_consumption, {"rows": len(refresh_consumption)}))
    unresolved = [row for row in attribution if row.get("resolution_status") == "unresolved" or row.get("attribution_kind") in {"missing_historical_binding", "conflicting_historical_binding", "unresolved_model"}]
    checks.append(check("attribution.unresolved_not_zero", all(row.get("counts_as_consumption") in {False, "false", "False", None} for row in unresolved), {"unresolved_rows": len(unresolved)}))
    bindings_before = 2740
    bindings = rows(HIST_SILVER / "report_model_binding.parquet")
    checks.append(check("lineage.binding_count_stable", len(bindings) == bindings_before, {"bindings": len(bindings)}))
    return checks


def scenario_checks() -> list[dict]:
    checks = []
    ownership = rows(VAL_SILVER / "ownership_assignment.parquet")
    checks.append(check("scenario.ownership.active", any(row.get("owner_status") == "active" and row.get("owner_kind") == "user" for row in ownership), {}))
    checks.append(check("scenario.ownership.departed", any(row.get("owner_status") == "departed" for row in ownership), {}))
    checks.append(check("scenario.ownership.non_person", any(row.get("owner_kind") in {"service", "group"} for row in ownership), {}))
    checks.append(check("scenario.ownership.multiple", len({row.get("owner_principal_id") for row in ownership if row.get("artifact_id") == "b1111111-1111-4111-8111-111111111111"}) >= 2, {}))
    checks.append(check("scenario.ownership.change", len({day(row.get("effective_from")) for row in ownership if row.get("artifact_id") == "b2222222-2222-4222-8222-222222222222"}) >= 2, {}))
    checks.append(check("scenario.ownership.absent", any(row.get("owner_status") == "absent" for row in ownership), {}))
    checks.append(check("scenario.ownership.unknown", any(row.get("owner_status") == "unknown" for row in ownership), {}))
    lifecycle = rows(VAL_SILVER / "content_lifecycle_observation.parquet")
    checks.append(check("scenario.lifecycle.created", any(row.get("created_at") for row in lifecycle), {}))
    checks.append(check("scenario.lifecycle.deleted", any(row.get("deleted_at") for row in lifecycle), {}))
    checks.append(check("scenario.lifecycle.unknown_creation", any(row.get("source_classification") == "unknown_creation" and not row.get("created_at") for row in lifecycle), {}))
    freshness = rows(VAL_SILVER / "freshness_requirement.parquet")
    checks.append(check("scenario.freshness.dependent", any(row.get("refresh_dependent") in {True, "true", "True"} and row.get("freshness_class") == "daily" for row in freshness), {}))
    checks.append(check("scenario.freshness.weekly", any(row.get("freshness_class") == "weekly" for row in freshness), {}))
    checks.append(check("scenario.freshness.not_dependent", any(row.get("refresh_dependent") in {False, "false", "False"} for row in freshness), {}))
    checks.append(check("scenario.freshness.unknown", any(row.get("refresh_dependent") is None for row in freshness), {}))
    checks.append(check("scenario.freshness.duration_change", len({row.get("duration_threshold_minutes") for row in freshness if row.get("model_id") == "c1111111-1111-4111-8111-111111111111"}) >= 2, {}))
    exceptions = rows(VAL_SILVER / "governance_exception.parquet")
    checks.append(check("scenario.exception.approved", any(row.get("exception_id") == "EX-APPROVED" and row.get("approval_status") == "approved" for row in exceptions), {}))
    checks.append(check("scenario.exception.unrelated_policy", any(row.get("exception_id") == "EX-OTHER-POLICY" for row in exceptions), {}))
    checks.append(check("scenario.exception.expired", any(row.get("exception_id") == "EX-EXPIRED" for row in exceptions), {}))
    checks.append(check("scenario.exception.revoked", any(row.get("approval_status") == "revoked" for row in exceptions), {}))
    admins = rows(VAL_SILVER / "approved_external_admin.parquet")
    checks.append(check("scenario.admin.workspace_scope", any(row.get("workspace_id") == "a1111111-1111-4111-8111-111111111111" and row.get("approval_status") == "approved" for row in admins), {}))
    checks.append(check("scenario.admin.other_workspace_expired", any(row.get("workspace_id") == "a2222222-2222-4222-8222-222222222222" and row.get("approval_status") == "expired" for row in admins), {}))
    workloads = rows(VAL_SILVER / "workload_requirement.parquet")
    checks.append(check("scenario.workload.named_user", any(row.get("license_requirement") == "named_user_power_bi" and row.get("capacity_placement") == "dedicated" for row in workloads), {}))
    checks.append(check("scenario.workload.shared_or_dedicated", any(row.get("capacity_placement") == "shared_or_dedicated" for row in workloads), {}))
    checks.append(check("scenario.workload.shared_only_change", any(row.get("capacity_placement") == "shared_only" for row in workloads), {}))
    licenses = rows(VAL_SILVER / "user_license_assignment.parquet")
    checks.append(check("scenario.license.multiple_origins", len(licenses) >= 2, {"rows": len(licenses)}))
    cap = rows(VAL_SILVER / "capacity_expenditure.parquet")
    checks.append(check("scenario.commercial.zero", any(str(row.get("amount")) in {"0", "0.0", "0.00"} for row in cap), {}))
    checks.append(check("scenario.commercial.partial", any(day(row.get("period_end")) == "2026-12-15" for row in cap), {}))
    checks.append(check("scenario.commercial.overlap", len([row for row in cap if day(row.get("period_start")) == "2026-12-01"]) >= 2, {}))
    events = {row.get("source_event_id"): row for row in rows(VAL_SILVER / "activity_event.parquet")}
    attribution = rows(VAL_SILVER / "activity_attribution.parquet")
    by_event = defaultdict(list)
    id_to_source = {row["activity_event_id"]: row.get("source_event_id") for row in events.values()}
    for row in attribution:
        by_event[id_to_source.get(row.get("activity_event_id"))].append(row)
    def kinds(event_id):
        return {row.get("attribution_kind") for row in by_event.get(event_id, [])}
    checks.append(check("scenario.attr.verified_event_model", "event_level_model" in kinds("evt-view-verified"), {"kinds": sorted(kinds("evt-view-verified"))}))
    checks.append(check("scenario.attr.unverified_download_binding", "indirect_model" in kinds("evt-download-unverified") or "event_level_model" not in kinds("evt-download-unverified"), {"kinds": sorted(kinds("evt-download-unverified"))}))
    checks.append(check("scenario.attr.non_consumption", "direct_model" not in kinds("evt-refresh-nonconsumption") and "event_level_model" not in kinds("evt-refresh-nonconsumption"), {"kinds": sorted(kinds("evt-refresh-nonconsumption"))}))
    checks.append(check("scenario.attr.native_model", "direct_model" in kinds("evt-analyze-dataset"), {"kinds": sorted(kinds("evt-analyze-dataset"))}))
    checks.append(check("scenario.attr.cross_workspace", "event_level_model" in kinds("evt-cross"), {"kinds": sorted(kinds("evt-cross"))}))
    checks.append(check("scenario.attr.missing_binding_event_model", "event_level_model" in kinds("evt-missing-bind"), {"kinds": sorted(kinds("evt-missing-bind"))}))
    checks.append(check("scenario.attr.unresolved_canonical", "unresolved_model" in kinds("evt-unknown-model"), {"kinds": sorted(kinds("evt-unknown-model"))}))
    checks.append(check("scenario.attr.missing_dataset_binding", "indirect_model" in kinds("evt-no-dataset") or "missing_historical_binding" in kinds("evt-no-dataset"), {"kinds": sorted(kinds("evt-no-dataset"))}))
    checks.append(check("scenario.attr.unsupported", "event_level_model" not in kinds("evt-unsupported"), {"kinds": sorted(kinds("evt-unsupported"))}))
    checks.append(check("scenario.attr.duplicate_event", len([row for row in events.values() if row.get("source_event_id") == "evt-dup"]) == 1, {}))
    checks.append(check("scenario.attr.structural_disagreement", "event_level_model" in kinds("evt-disagree"), {"kinds": sorted(kinds("evt-disagree"))}))
    bindings = rows(VAL_SILVER / "report_model_binding.parquet")
    checks.append(check("scenario.attr.lineage_independent", len(bindings) > 0, {"bindings": len(bindings)}))
    checks.append(check("scenario.attr.binding_change_before", "indirect_model" in kinds("evt-change-before") and any(row.get("target_artifact_id") == "c1111111-1111-4111-8111-111111111111" for row in by_event.get("evt-change-before", [])), {"kinds": sorted(kinds("evt-change-before"))}))
    checks.append(check("scenario.attr.binding_change_after", "indirect_model" in kinds("evt-change-after") and any(row.get("target_artifact_id") == "c2222222-2222-4222-8222-222222222222" for row in by_event.get("evt-change-after", [])), {"kinds": sorted(kinds("evt-change-after"))}))
    checks.append(check("scenario.attr.later_effective", "indirect_model" in kinds("evt-effective"), {"kinds": sorted(kinds("evt-effective"))}))
    checks.append(check("scenario.attr.later_without_effective", "missing_historical_binding" in kinds("evt-late") and "event_level_model" not in kinds("evt-late"), {"kinds": sorted(kinds("evt-late"))}))
    checks.append(check("scenario.attr.conflicting_binding", "conflicting_historical_binding" in kinds("evt-conflict") and "event_level_model" not in kinds("evt-conflict"), {"kinds": sorted(kinds("evt-conflict"))}))
    checks.append(check("scenario.attr.multiple_paths_same_model", len([row for row in by_event.get("evt-view-verified", []) if row.get("counts_as_consumption") in {True, "true", "True"} and row.get("attribution_kind") in {"event_level_model", "indirect_model", "direct_model"}]) == 1, {}))
    deleted = [row.get("artifact_id") for row in lifecycle if row.get("deleted_at")]
    checks.append(check("scenario.lifecycle.incomplete_absence", deleted == ["b2222222-2222-4222-8222-222222222222"] or set(deleted) == {"b2222222-2222-4222-8222-222222222222"}, {"deleted": deleted}))
    temporal = rows(VAL_SILVER / "observation_temporal_evidence.parquet")
    checks.append(check("scenario.temporal.present", len(temporal) > 0, {"rows": len(temporal)}))
    cutoff_tables = ROOT / "runtime" / "de07a1-validation-cutoff" / "kinfield-silver-de07a1-validation-1" / "silver-schema-0" / "current" / "tables"
    cutoff_events = {row.get("source_event_id") for row in rows(cutoff_tables / "activity_event.parquet")}
    checks.append(check("scenario.attr.cutoff_excludes_later_evidence", "evt-after-cutoff" not in cutoff_events and "evt-view-verified" in cutoff_events, {"cutoff_events": sorted(cutoff_events)}))
    return checks


def independently_eligible(observation: dict, cutoff: str) -> bool:
    timing = observation.get("timing") or {}
    available = stamp(timing.get("evidence_availability_time"))
    observed = stamp(timing.get("source_observation_time"))
    origin = ((observation.get("provenance") or {}).get("origin") or "")
    replay_persisted = bool(available and available.startswith("2026-12-16"))
    if origin in {"historical_replay", "supplementary"} and (origin == "historical_replay" or replay_persisted):
        if observed and observed > cutoff:
            return False
        if available and available > cutoff and not replay_persisted:
            return False
        return True
    if available and available > cutoff:
        return False
    return True


def eligible_observation_ids(cutoff: str) -> set[str]:
    reader = BronzeEvidenceReader(HIST_BRONZE)
    return {observation["observation_id"] for observation in reader.enumerate() if independently_eligible(observation, cutoff)}


def cutoff_dir(cutoff: str) -> Path:
    return ROOT / "runtime" / f"de07a1-cutoff-{cutoff[:10]}" / "kinfield-evidence-4" / "silver-schema-0" / "current" / "tables"


def assessment_checks() -> list[dict]:
    checks = []
    results = []
    for assessment_date, version, cutoff in ASSESSMENTS:
        tables = cutoff_dir(cutoff)
        ownership = rows(tables / "ownership_assignment.parquet")
        lifecycle = rows(tables / "content_lifecycle_observation.parquet")
        freshness = rows(tables / "freshness_requirement.parquet")
        exceptions = rows(tables / "governance_exception.parquet")
        admins = rows(tables / "approved_external_admin.parquet")
        workloads = rows(tables / "workload_requirement.parquet")
        cap = rows(tables / "capacity_expenditure.parquet")
        attribution = rows(tables / "activity_attribution.parquet")
        events = {row["activity_event_id"]: row for row in rows(tables / "activity_event.parquet")}
        own = [row for row in ownership if (not row.get("effective_from") or day(row.get("effective_from")) <= assessment_date) and (not row.get("effective_to") or day(row.get("effective_to")) >= assessment_date)]
        life = [row for row in lifecycle if not row.get("deleted_at") or day(row.get("deleted_at")) > assessment_date]
        spend = [row for row in cap if day(row.get("period_start")) and day(row.get("period_start")) <= assessment_date]
        attr = [row for row in attribution if not events.get(row.get("activity_event_id"), {}).get("event_at") or day(events[row["activity_event_id"]].get("event_at")) <= assessment_date]
        results.append({
            "assessment_date": assessment_date,
            "assessment_version": version,
            "cutoff": cutoff,
            "cutoff_tables": str(tables),
            "ownership_rows": len(own),
            "ownership_with_status": sum(1 for row in own if row.get("owner_status")),
            "lifecycle_rows": len(life),
            "lifecycle_created": sum(1 for row in life if row.get("created_at")),
            "freshness_rows": len(freshness),
            "freshness_refresh_dependent_known": sum(1 for row in freshness if row.get("refresh_dependent") is not None),
            "exception_rows": len(exceptions),
            "admin_rows": len(admins),
            "workload_rows": len(workloads),
            "workload_placement_known": sum(1 for row in workloads if row.get("capacity_placement")),
            "expenditure_rows": len(spend),
            "expenditure_period_end": sum(1 for row in spend if row.get("period_end")),
            "activity_events": len(events),
            "attribution_rows": len(attr),
            "event_level_model": sum(1 for row in attr if row.get("attribution_kind") == "event_level_model"),
        })
    original = next(item for item in results if item["assessment_version"] == "kinfield-assessment-1" and item["assessment_date"] == "2026-08-31")
    restated = next(item for item in results if item["assessment_version"] == "kinfield-assessment-1-restated")
    restored = all(item["ownership_with_status"] > 0 and item["lifecycle_created"] > 0 and item["freshness_refresh_dependent_known"] > 0 and item["exception_rows"] > 0 and item["admin_rows"] > 0 and item["workload_placement_known"] > 0 and item["expenditure_period_end"] > 0 for item in results)
    checks.append(check("assessments.eight_contexts", len(results) == 8 and restored, results))
    checks.append(check("assessments.august_restatement", restated["cutoff"] > original["cutoff"] and restated["activity_events"] > original["activity_events"], {"original": original, "restated": restated}))
    original_events = rows(cutoff_dir("2026-09-01T00:00:00Z") / "activity_event.parquet")
    restated_events = rows(cutoff_dir("2026-09-16T00:00:00Z") / "activity_event.parquet")
    original_aug15 = [row for row in original_events if day(row.get("event_at")) == "2026-08-15"]
    restated_aug15 = [row for row in restated_events if day(row.get("event_at")) == "2026-08-15"]
    checks.append(check("assessments.68_event_recovery", len(restated_aug15) - len(original_aug15) == 68, {"original": len(original_aug15), "restated": len(restated_aug15), "delta": len(restated_aug15) - len(original_aug15)}))
    checks.append(check("assessments.measurement_period_not_expanded", restated["assessment_date"] == original["assessment_date"] == "2026-08-31", {"original": original["assessment_date"], "restated": restated["assessment_date"]}))
    return checks


def reconcile_previous() -> dict:
    previous_path = ROOT / "runtime" / "de06f-historical-silver" / "kinfield-evidence-4" / "silver-schema-0" / "current" / "tables" / "activity_attribution.parquet"
    previous = rows(previous_path)
    current = rows(HIST_SILVER / "activity_attribution.parquet")
    events = {row["activity_event_id"]: row for row in rows(HIST_SILVER / "activity_event.parquet")}
    prev_missing = {row["activity_event_id"] for row in previous if row.get("attribution_kind") == "missing_historical_binding"}
    prev_conflict = {row["activity_event_id"] for row in previous if row.get("attribution_kind") == "conflicting_historical_binding"}
    current_by_event = defaultdict(list)
    for row in current:
        current_by_event[row["activity_event_id"]].append(row)
    def disposition(event_ids):
        counts = Counter()
        operations = Counter()
        for event_id in event_ids:
            kinds = {row.get("attribution_kind") for row in current_by_event.get(event_id, [])}
            operations[events.get(event_id, {}).get("operation_name")] += 1
            if "event_level_model" in kinds:
                counts["resolved_event_level"] += 1
            elif "indirect_model" in kinds:
                counts["resolved_historical_binding"] += 1
            elif "conflicting_historical_binding" in kinds:
                counts["remain_conflicting"] += 1
            elif "missing_historical_binding" in kinds or "unresolved_model" in kinds:
                counts["remain_unresolved"] += 1
            else:
                counts["other"] += 1
        return {"counts": dict(counts), "operations": dict(operations), "population": len(event_ids)}
    models = {row["model_id"] for row in rows(HIST_SILVER / "semantic_model.parquet")}
    consumed = {row.get("target_artifact_id") for row in current if row.get("counts_as_consumption") in {True, "true", "True"} and row.get("attribution_kind") in {"event_level_model", "indirect_model", "direct_model"}}
    target = "a118e99c-cf4d-5817-a886-8209275d2426"
    return {
        "previous_kinds": dict(Counter(row.get("attribution_kind") for row in previous)),
        "current_kinds": dict(Counter(row.get("attribution_kind") for row in current)),
        "missing_420": disposition(prev_missing),
        "conflict_336": disposition(prev_conflict),
        "model_a118e99c_consumption_known": target in consumed,
        "model_a118e99c_present": target in models,
        "current_event_level": sum(1 for row in current if row.get("attribution_kind") == "event_level_model"),
        "current_unresolved_model": sum(1 for row in current if row.get("attribution_kind") in {"missing_historical_binding", "conflicting_historical_binding", "unresolved_model"}),
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    checks = historical_checks() + scenario_checks() + assessment_checks()
    reconciliation = reconcile_previous()
    payload = {
        "checks": checks,
        "passed": sum(1 for item in checks if item["ok"]),
        "failed": [item["name"] for item in checks if not item["ok"]],
        "reconciliation": reconciliation,
    }
    (OUT / "validation-results.json").write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"passed": payload["passed"], "failed": payload["failed"], "reconciliation": reconciliation}, indent=2, default=str))
    return 0 if not payload["failed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
