"""Independently recompute DE-07B KPI populations from Silver v2 evidence.

This validator does not import Gold v2 transformation code. It authors its own
historical selection, eligibility, exception, and aggregation rules.
"""

from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from pathlib import Path

from platform_intelligence.gold_v2.io import read_parquet_rows

PROJECT = Path(__file__).resolve().parents[1]
SILVER = PROJECT / "runtime" / "de07a1-replay-silver" / "kinfield-evidence-4" / "silver-schema-0" / "current" / "tables"
GOLD = PROJECT / "runtime" / "de07b1-gold-v2" / "kinfield-evidence-4" / "gold-schema-0" / "current" / "tables"
TOLERANCE = 1e-12
REPLAY_DAY = "2026-12-16"


def load(name: str) -> list[dict]:
    return read_parquet_rows(SILVER / f"{name}.parquet")


def norm(value) -> str | None:
    if value in {None, ""}:
        return None
    return str(value).replace("+00:00", "Z").replace(" ", "T")


def day(value) -> date | None:
    text = norm(value)
    if not text:
        return None
    return date.fromisoformat(text[:10])


def eligible(available, observed, cutoff: str) -> bool:
    available_text = norm(available)
    observed_text = norm(observed)
    if available_text and available_text.startswith(REPLAY_DAY):
        if observed_text and observed_text[:10] > cutoff[:10]:
            return False
        return True
    if available_text and available_text > cutoff:
        return False
    return True


def observed_at(row: dict, temporal: dict) -> str | None:
    evidence = temporal.get(row.get("source_observation_id") or "") or {}
    return evidence.get("source_observation_time") or evidence.get("snapshot_time") or evidence.get("event_at") or row.get("source_observation_time")


SELECTION_CONTRACT = json.loads((PROJECT / "config" / "contracts" / "gold" / "historical-attribute-selection.json").read_text(encoding="utf-8"))
SKIP_FIELDS = {
    "source_observation_id",
    "evidence_availability_at",
    "completeness_status",
    "lineage_id",
    "transformation_run_id",
    "tenant_id",
    "acquired_at",
    "source_id",
}


def source_of(row: dict, temporal: dict) -> str | None:
    return row.get("source_id") or (temporal.get(row.get("source_observation_id") or "") or {}).get("source_id")


def expresses(source_id: str | None, observation_table: str | None, field: str) -> bool:
    if not source_id or not observation_table:
        return True
    source_map = (SELECTION_CONTRACT.get("observation_tables") or {}).get(observation_table) or {}
    if source_id not in source_map:
        return True
    return field in set(source_map.get(source_id) or [])


def preference_for(source_id: str | None, observation_table: str | None, field: str, prefer_source: str | None) -> int:
    preferred = (SELECTION_CONTRACT.get("preferred_sources") or {}).get(f"{observation_table}.{field}")
    if preferred and source_id in preferred:
        return len(preferred) - preferred.index(source_id)
    table_preferred = (SELECTION_CONTRACT.get("preferred_sources") or {}).get(observation_table or "")
    if table_preferred and source_id in table_preferred:
        return len(table_preferred) - table_preferred.index(source_id)
    if prefer_source and source_id == prefer_source:
        return 1
    return 0


def latest(rows, temporal, identity, assessment: date, cutoff: str, prefer_source: str | None = None, observation_table: str | None = None) -> dict:
    chosen: dict[str, list] = {}
    for row in rows:
        key = row.get(identity)
        if not key:
            continue
        observed = observed_at(row, temporal)
        available = row.get("evidence_availability_at") or (temporal.get(row.get("source_observation_id") or "") or {}).get("evidence_availability_at")
        if not eligible(available, observed, cutoff):
            continue
        observed_day = day(observed)
        if observed_day and observed_day > assessment:
            continue
        source_id = source_of(row, temporal)
        preference = 1 if prefer_source and source_id == prefer_source else 0
        chosen.setdefault(key, []).append((norm(observed) or "", preference, row))
    selected = {}
    for key, candidates in chosen.items():
        ordered = sorted(candidates, key=lambda item: (item[0], item[1], str(item[2].get("source_observation_id") or "")), reverse=True)
        merged = dict(ordered[0][2])
        latest_stamp = ordered[0][0]
        for field in list(merged):
            if field in SKIP_FIELDS or field == identity:
                continue
            relevant = []
            for stamp, _preference, row in ordered:
                source_id = source_of(row, temporal)
                value = row.get(field)
                source_expresses = expresses(source_id, observation_table, field)
                if value not in {None, ""} or value == "" or source_expresses:
                    relevant.append((stamp, preference_for(source_id, observation_table, field, prefer_source), row, source_expresses))
            if not relevant:
                merged[field] = None
                continue
            relevant.sort(key=lambda item: (item[0], item[1], str(item[2].get("source_observation_id") or "")), reverse=True)
            chosen_stamp, _pref, chosen_row, source_expresses = relevant[0]
            chosen_value = chosen_row.get(field)
            completeness = chosen_row.get("completeness_status") or (temporal.get(chosen_row.get("source_observation_id") or "") or {}).get("completeness_status") or "unknown"
            if chosen_value not in {None, ""} or chosen_value == "":
                merged[field] = chosen_value
                continue
            if completeness in {"complete", "complete_empty"} and source_expresses:
                merged[field] = None
                continue
            carried = None
            if completeness == "partial":
                for _stamp, _pref, row, _expresses in relevant[1:]:
                    if row.get(field) not in {None, ""}:
                        carried = row.get(field)
                        break
            merged[field] = carried
            _ = (latest_stamp, chosen_stamp)
        selected[key] = merged
    return selected


def in_effect(start, end, assessment: date) -> bool:
    start_day = day(start)
    end_day = day(end)
    if start_day and start_day > assessment:
        return False
    if end_day and assessment > end_day:
        return False
    return True


def ratio(numerator, denominator):
    if not denominator:
        return None
    return numerator / denominator


def main() -> int:
    config = json.loads((PROJECT / "config" / "analytics.json").read_text(encoding="utf-8"))
    tables = {path.stem: load(path.stem) for path in SILVER.glob("*.parquet")}
    temporal = {row["source_observation_id"]: row for row in tables["observation_temporal_evidence"] if row.get("source_observation_id")}
    workspace_ids = {row["workspace_key"]: row["workspace_id"] for row in tables["workspace"]}
    report_ids = {row["report_key"]: row["report_id"] for row in tables["report"]}
    model_ids = {row["model_key"]: row["model_id"] for row in tables["semantic_model"]}
    policy = json.loads(tables["governance_policy"][0]["policy_document"]) if isinstance(tables["governance_policy"][0].get("policy_document"), str) else tables["governance_policy"][0].get("policy_document")
    max_direct = int(policy.get("max_direct_users") or 0)
    required_tag = policy.get("required_workspace_tag")
    gold_kpis = {
        (row["assessment_date"], row["assessment_version"], row["kpi_id"]): row
        for row in read_parquet_rows(GOLD / "fact_assessment_kpi.parquet")
    }
    gold_contrib = read_parquet_rows(GOLD / "fact_kpi_contribution.parquet")
    results = []
    failures = []
    for run in config["assessment_runs"]:
        assessment = date.fromisoformat(run["assessment_date"])
        version = run["assessment_version"]
        cutoff = run["evidence_cutoff"]
        workspaces = latest(tables["workspace_observation"], temporal, "workspace_key", assessment, cutoff, "fabric.admin_workspaces", "workspace_observation")
        reports = latest(tables["report_observation"], temporal, "report_key", assessment, cutoff, observation_table="report_observation")
        models = latest(tables["semantic_model_observation"], temporal, "model_key", assessment, cutoff, observation_table="semantic_model_observation")
        principals = latest(tables["directory_principal_observation"], temporal, "principal_key", assessment, cutoff, observation_table="directory_principal_observation")
        principal_ids = {row["principal_key"]: row for row in tables["directory_principal"]}
        shared = set()
        personal = set()
        tags = {}
        for key, row in workspaces.items():
            workspace_id = workspace_ids.get(key) or row.get("workspace_id")
            classification = "personal" if row.get("workspace_type") == "Personal" else "shared"
            if row.get("workspace_state") == "Deleted":
                classification = "deleted"
            if classification == "shared":
                shared.add(workspace_id)
            elif classification == "personal":
                personal.add(workspace_id)
            tags[workspace_id] = row.get("workspace_tags")
        report_ws = {}
        for key, row in reports.items():
            report_id = report_ids.get(key)
            if report_id:
                report_ws[report_id] = workspace_ids.get(row.get("workspace_key"))
        model_ws = {}
        for key, row in models.items():
            model_id = model_ids.get(key)
            if model_id:
                model_ws[model_id] = workspace_ids.get(row.get("workspace_key"))
        lifecycle = {}
        for row in tables["content_lifecycle_observation"]:
            observed = observed_at(row, temporal)
            available = row.get("evidence_availability_at") or (temporal.get(row.get("source_observation_id") or "") or {}).get("evidence_availability_at")
            if not eligible(available, observed, cutoff):
                continue
            if not in_effect(row.get("effective_from") or row.get("created_at"), row.get("effective_to"), assessment):
                continue
            created_day = day(row.get("created_at"))
            if created_day and created_day > assessment:
                continue
            current = lifecycle.get(row["artifact_id"])
            if current is None or str(row.get("effective_from") or "") >= str(current.get("effective_from") or ""):
                lifecycle[row["artifact_id"]] = row
        coverage_days = set()
        window_start = assessment - timedelta(days=89)
        for row in tables["activity_coverage_period"]:
            activity_day = str(row.get("activity_date"))[:10]
            available = row.get("available_at") or row.get("evidence_availability_at")
            if not eligible(available, activity_day, cutoff):
                continue
            if row.get("coverage_status") in {"complete", "complete_empty"}:
                coverage_days.add(activity_day)
        coverage_ok = all((window_start + timedelta(days=offset)).isoformat() in coverage_days for offset in range(90))
        events = {}
        for row in tables["activity_event"]:
            observed = row.get("event_at")
            if not eligible(row.get("evidence_availability_at"), observed, cutoff):
                continue
            event_day = day(observed)
            if event_day and event_day <= assessment:
                events[row["activity_event_id"]] = row
        consumed = set()
        unresolved_models = set()
        unresolved_reports = set()
        seen = set()
        for row in tables["activity_attribution"]:
            if row.get("activity_event_id") not in events:
                continue
            kind = row.get("attribution_kind")
            counts = bool(row.get("counts_as_consumption"))
            resolved = row.get("resolution_status") == "resolved"
            consumption = counts and resolved and kind not in {"competing_structural_binding", "missing_historical_binding"}
            target = row.get("target_artifact_id")
            item_type = "report" if kind == "direct_report" else ("semantic_model" if kind in {"event_level_model", "indirect_model", "direct_model"} else None)
            event = events[row["activity_event_id"]]
            if not resolved or kind == "missing_historical_binding":
                if event.get("report_id"):
                    unresolved_reports.add(event.get("report_id"))
                if event.get("model_id"):
                    unresolved_models.add(event.get("model_id"))
            key = (row.get("activity_event_id"), target, item_type)
            if consumption and target and item_type and key not in seen:
                seen.add(key)
                event_day = day(event.get("event_at"))
                if event_day and window_start <= event_day <= assessment:
                    consumed.add((item_type, target))
        unused_num = unused_den = unused_unknown = 0
        unused_entities = {"numerator": set(), "denominator": set()}
        items = [("report", report_id, workspace_id) for report_id, workspace_id in report_ws.items()] + [
            ("semantic_model", model_id, workspace_id) for model_id, workspace_id in model_ws.items()
        ]
        for item_type, artifact_id, workspace_id in items:
            life = lifecycle.get(artifact_id)
            created = day(None if not life else life.get("created_at"))
            deleted = day(None if not life else life.get("deleted_at"))
            if not life or (deleted and deleted <= assessment) or workspace_id not in shared or created is None:
                if life and workspace_id in shared and created is None:
                    unused_unknown += 1
                continue
            age = (assessment - created).days
            if age < 90:
                continue
            if not coverage_ok:
                unused_unknown += 1
                continue
            unresolved = artifact_id in (unresolved_reports if item_type == "report" else unresolved_models)
            used = (item_type, artifact_id) in consumed
            if unresolved and not used:
                unused_unknown += 1
                continue
            unused_den += 1
            unused_entities["denominator"].add(artifact_id)
            if not used:
                unused_num += 1
                unused_entities["numerator"].add(artifact_id)
        unused_status = "insufficient" if (not coverage_ok or unused_unknown) else ("not_applicable" if unused_den == 0 else "available")
        unused_actual = None if unused_status != "available" else ratio(unused_num, unused_den)

        freshness = {}
        for row in tables["freshness_requirement"]:
            observed = observed_at(row, temporal)
            available = row.get("evidence_availability_at") or (temporal.get(row.get("source_observation_id") or "") or {}).get("evidence_availability_at")
            if eligible(available, observed, cutoff):
                freshness[row["model_id"]] = row
        refresh_by_model = {}
        truncated_models = set()
        as_of = f"{assessment.isoformat()}T23:59:59Z"
        model_native_ids = {row["model_id"] for row in tables["semantic_model"]}
        latest_refresh_completeness = {}
        for row in tables.get("completeness_record") or []:
            if row.get("scope_kind") != "resource" or row.get("scope_key") not in model_native_ids:
                continue
            observed = observed_at(row, temporal)
            available = row.get("evidence_availability_at") or (temporal.get(row.get("source_observation_id") or "") or {}).get("evidence_availability_at")
            if not eligible(available, observed, cutoff):
                continue
            stamp = str(observed or available or "")
            current = latest_refresh_completeness.get(row["scope_key"])
            if current is None or stamp >= current[0]:
                latest_refresh_completeness[row["scope_key"]] = (stamp, row.get("completeness_status"))
        truncated_models = {model_id for model_id, (_stamp, status) in latest_refresh_completeness.items() if status in {"truncated", "partial", "incomplete"}}
        for row in tables["refresh_event"]:
            ended = row.get("ended_at") or row.get("started_at")
            if not eligible(row.get("evidence_availability_at"), ended, cutoff):
                continue
            ended_text = norm(ended)
            if ended_text and ended_text[:10] > assessment.isoformat():
                continue
            if row.get("completeness_status") in {"truncated", "partial", "incomplete"}:
                truncated_models.add(row["model_id"])
            refresh_by_model.setdefault(row["model_id"], []).append(row)
        stale_num = stale_den = stale_unknown = 0
        stale_entities = {"numerator": set(), "denominator": set()}
        for model_id in model_ws:
            req = freshness.get(model_id)
            events_r = refresh_by_model.get(model_id) or []
            dependent = None if not req else req.get("refresh_dependent")
            threshold = None if not req else req.get("required_freshness_hours")
            if dependent is False:
                continue
            if model_id in truncated_models or req is None or dependent is None or threshold is None or not events_r:
                stale_unknown += 1
                continue
            successes = [row for row in events_r if row.get("refresh_status") == "Completed" and row.get("ended_at")]
            if not successes:
                stale_unknown += 1
                continue
            latest_success = max(successes, key=lambda row: str(row.get("ended_at")))
            success_text = norm(latest_success.get("ended_at"))
            # Independent hour calculation from ISO timestamps without Gold helpers.
            from datetime import datetime

            success_at = datetime.fromisoformat(success_text.replace("Z", "+00:00"))
            as_of_at = datetime.fromisoformat(as_of.replace("Z", "+00:00"))
            hours = (as_of_at - success_at).total_seconds() / 3600.0
            stale_den += 1
            stale_entities["denominator"].add(model_id)
            if hours > float(threshold):
                stale_num += 1
                stale_entities["numerator"].add(model_id)
        stale_status = "insufficient" if stale_unknown else ("not_applicable" if stale_den == 0 else "available")
        stale_actual = None if stale_status != "available" else ratio(stale_num, stale_den)

        owners = {}
        for row in tables["ownership_assignment"]:
            observed = observed_at(row, temporal)
            available = row.get("evidence_availability_at") or (temporal.get(row.get("source_observation_id") or "") or {}).get("evidence_availability_at")
            if not eligible(available, observed, cutoff):
                continue
            if not in_effect(row.get("effective_from"), row.get("effective_to"), assessment):
                continue
            owners.setdefault(row["artifact_id"], []).append(row)
        orphan_num = orphan_den = orphan_unknown = 0
        orphan_entities = {"numerator": set(), "denominator": set()}
        for item_type, artifact_id, workspace_id in items:
            life = lifecycle.get(artifact_id)
            deleted = day(None if not life else life.get("deleted_at"))
            if workspace_id not in shared or not life or (deleted and deleted <= assessment):
                continue
            assigned = owners.get(artifact_id) or []
            if not assigned:
                orphan_unknown += 1
                continue
            valid = False
            unresolved_owner = False
            invalid_only = True
            for owner in assigned:
                kind = owner.get("owner_kind")
                status = owner.get("owner_status")
                if status == "active" and kind in {"user", "service", "group"}:
                    valid = True
                    invalid_only = False
                elif status not in {"departed", "disabled", "absent"} and kind != "none":
                    unresolved_owner = True
                    invalid_only = False
            if unresolved_owner and not valid:
                orphan_unknown += 1
                continue
            orphan_den += 1
            orphan_entities["denominator"].add(artifact_id)
            if invalid_only and not valid:
                orphan_num += 1
                orphan_entities["numerator"].add(artifact_id)
        orphan_status = "insufficient" if orphan_unknown else ("not_applicable" if orphan_den == 0 else "available")
        orphan_actual = None if orphan_status != "available" else ratio(orphan_num, orphan_den)

        access_rows = []
        assessment_stamps = {}
        for row in tables["workspace_role_assignment"]:
            observed = observed_at(row, temporal)
            available = row.get("evidence_availability_at") or (temporal.get(row.get("source_observation_id") or "") or {}).get("evidence_availability_at")
            if not eligible(available, observed, cutoff):
                continue
            observed_day = day(observed)
            if observed_day != assessment:
                continue
            workspace_id = workspace_ids.get(row.get("workspace_key"))
            source_id = row.get("source_id") or (temporal.get(row.get("source_observation_id") or "") or {}).get("source_id")
            preference = 1 if source_id == "powerbi.workspace_access" else 0
            current = assessment_stamps.get(workspace_id)
            stamp = (str(observed or ""), preference)
            if current is None or stamp > current:
                assessment_stamps[workspace_id] = stamp
        for row in tables["workspace_role_assignment"]:
            observed = observed_at(row, temporal)
            available = row.get("evidence_availability_at") or (temporal.get(row.get("source_observation_id") or "") or {}).get("evidence_availability_at")
            workspace_id = workspace_ids.get(row.get("workspace_key"))
            source_id = row.get("source_id") or (temporal.get(row.get("source_observation_id") or "") or {}).get("source_id")
            preference = 1 if source_id == "powerbi.workspace_access" else 0
            if assessment_stamps.get(workspace_id) != (str(observed or ""), preference):
                continue
            if not eligible(available, observed, cutoff):
                continue
            access_rows.append(row)
        access_present = {workspace_ids.get(row.get("workspace_key")) for row in access_rows}
        for row in tables.get("completeness_record") or []:
            if row.get("scope_kind") != "resource" or row.get("completeness_status") != "complete_empty":
                continue
            observed = observed_at(row, temporal)
            available = row.get("evidence_availability_at") or (temporal.get(row.get("source_observation_id") or "") or {}).get("evidence_availability_at")
            if not eligible(available, observed, cutoff):
                continue
            if day(observed) == assessment:
                access_present.add(row.get("scope_key"))

        def exception_applies(workspace_id, exception_type):
            for row in tables["governance_exception"]:
                observed = observed_at(row, temporal)
                available = row.get("evidence_availability_at") or (temporal.get(row.get("source_observation_id") or "") or {}).get("evidence_availability_at")
                if not eligible(available, observed, cutoff):
                    continue
                if row.get("workspace_id") != workspace_id or row.get("exception_type") != exception_type:
                    continue
                if row.get("approval_status") != "approved":
                    continue
                if in_effect(row.get("effective_from"), row.get("effective_to"), assessment):
                    return True
            return False

        individual_num = individual_den = individual_unknown = 0
        individual_entities = {"numerator": set(), "denominator": set()}
        missing_shared = 0
        for workspace_id in shared:
            if exception_applies(workspace_id, "direct_user_limit"):
                continue
            if workspace_id not in access_present:
                individual_unknown += 1
                missing_shared += 1
                continue
            directs = {
                row.get("principal_id")
                for row in access_rows
                if workspace_ids.get(row.get("workspace_key")) == workspace_id
                and row.get("principal_type") == "User"
                and row.get("workspace_role") in {"Member", "Contributor", "Viewer"}
            }
            individual_den += 1
            individual_entities["denominator"].add(workspace_id)
            if len(directs) > max_direct:
                individual_num += 1
                individual_entities["numerator"].add(workspace_id)
        missing_share = (missing_shared / len(shared)) if shared else 0.0
        individual_status = "unavailable" if missing_share > 0.10 else ("not_applicable" if individual_den == 0 else "available")
        individual_actual = None if individual_status != "available" else ratio(individual_num, individual_den)

        permission_rows = []
        latest_perm = {}
        candidates = []
        for row in tables["artifact_permission_assignment"]:
            observed = observed_at(row, temporal)
            available = row.get("evidence_availability_at") or (temporal.get(row.get("source_observation_id") or "") or {}).get("evidence_availability_at")
            if not eligible(available, observed, cutoff):
                continue
            observed_day = day(observed)
            if observed_day and observed_day > assessment:
                continue
            if not in_effect(row.get("effective_from") or "2026-04-01", row.get("effective_to"), assessment):
                continue
            candidates.append((row, observed))
            stamp = str(observed or "")
            artifact_key = row.get("artifact_key") or ""
            if stamp >= latest_perm.get(artifact_key, ""):
                latest_perm[artifact_key] = stamp
        artifact_lookup = {}
        for row in tables["report"]:
            artifact_lookup[row.get("artifact_key")] = row.get("report_id")
            artifact_lookup[row.get("report_key")] = row.get("report_id")
        for row, observed in candidates:
            if str(observed or "") != latest_perm.get(row.get("artifact_key") or "", "") and observed:
                continue
            permission_rows.append({**row, "artifact_id": artifact_lookup.get(row.get("artifact_key"))})
        share_num = share_den = share_unknown = 0
        share_entities = {"numerator": set(), "denominator": set()}
        if not personal:
            share_status = "not_applicable"
            share_actual = None
        else:
            for workspace_id in personal:
                if exception_applies(workspace_id, "personal_sharing"):
                    continue
                if workspace_id not in access_present:
                    share_unknown += 1
                    continue
                owners_ws = {
                    row.get("principal_id")
                    for row in access_rows
                    if workspace_ids.get(row.get("workspace_key")) == workspace_id and row.get("workspace_role") == "Admin"
                }
                non_owner_ws = any(
                    row.get("principal_id") not in owners_ws and row.get("workspace_role") in {"Admin", "Member", "Contributor", "Viewer"}
                    for row in access_rows
                    if workspace_ids.get(row.get("workspace_key")) == workspace_id
                )
                workspace_reports = [report_id for report_id, ws in report_ws.items() if ws == workspace_id]
                missing_permission = any(not [row for row in permission_rows if row.get("artifact_id") == report_id] for report_id in workspace_reports)
                if missing_permission:
                    share_unknown += 1
                    continue
                non_owner_item = any(
                    row.get("workspace_id") == workspace_id
                    and row.get("observation_kind") != "empty"
                    and row.get("principal_id")
                    and row.get("principal_id") not in owners_ws
                    and row.get("access_right") not in {None, "Owner"}
                    for row in permission_rows
                ) or any(
                    row.get("artifact_id") in workspace_reports
                    and row.get("observation_kind") != "empty"
                    and row.get("principal_id")
                    and row.get("principal_id") not in owners_ws
                    and row.get("access_right") not in {None, "Owner"}
                    for row in permission_rows
                )
                share_den += 1
                share_entities["denominator"].add(workspace_id)
                if non_owner_ws or non_owner_item:
                    share_num += 1
                    share_entities["numerator"].add(workspace_id)
            share_status = "insufficient" if share_unknown else "available"
            share_actual = None if share_status != "available" else ratio(share_num, share_den)

        principal_enabled = {}
        principal_guest = {}
        for key, row in principals.items():
            identity = principal_ids.get(key) or {}
            principal_id = identity.get("principal_id")
            if principal_id:
                principal_enabled[principal_id] = row.get("account_enabled")
                principal_guest[principal_id] = row.get("user_type") == "Guest"
        bad = compliance_den = compliance_unknown = 0
        compliance_entities = {"numerator": set(), "denominator": set()}
        for workspace_id in shared:
            if exception_applies(workspace_id, "structural_compliance"):
                continue
            if workspace_id not in access_present:
                compliance_unknown += 1
                continue
            admins = [
                row
                for row in access_rows
                if workspace_ids.get(row.get("workspace_key")) == workspace_id and row.get("workspace_role") == "Admin"
            ]
            valid_admin = any(row.get("principal_type") == "User" and principal_enabled.get(row.get("principal_id")) for row in admins)
            tag_text = tags.get(workspace_id)
            missing_tag = required_tag not in str(tag_text or "")
            compliance_den += 1
            compliance_entities["denominator"].add(workspace_id)
            if (not valid_admin) or missing_tag:
                bad += 1
                compliance_entities["numerator"].add(workspace_id)
        compliance_status = "insufficient" if compliance_unknown else ("not_applicable" if compliance_den == 0 else "available")
        compliance_actual = None if compliance_status == "not_applicable" else ratio(bad, compliance_den)

        approved = {
            (row.get("workspace_id"), row.get("principal_id"))
            for row in tables["approved_external_admin"]
            if eligible(
                row.get("evidence_availability_at") or (temporal.get(row.get("source_observation_id") or "") or {}).get("evidence_availability_at"),
                observed_at(row, temporal),
                cutoff,
            )
            and in_effect(row.get("effective_from") or "2026-04-01", row.get("effective_to"), assessment)
        }
        sprawl = elevated_den = elevated_unknown = 0
        elevated_entities = {"numerator": set(), "denominator": set()}
        for workspace_id in shared:
            if workspace_id not in access_present:
                elevated_unknown += 1
                continue
            admins = [
                row
                for row in access_rows
                if workspace_ids.get(row.get("workspace_key")) == workspace_id and row.get("workspace_role") == "Admin"
            ]
            member_admins = 0
            violation = False
            for admin in admins:
                guest = principal_guest.get(admin.get("principal_id"))
                pair = (workspace_id, admin.get("principal_id"))
                if guest and pair not in approved:
                    violation = True
                if not guest:
                    member_admins += 1
            if member_admins > 1:
                violation = True
            elevated_den += 1
            elevated_entities["denominator"].add(workspace_id)
            if violation:
                sprawl += 1
                elevated_entities["numerator"].add(workspace_id)
        elevated_status = "insufficient" if elevated_unknown else ("not_applicable" if elevated_den == 0 else "available")
        elevated_actual = None if elevated_status == "not_applicable" else ratio(sprawl, elevated_den)

        independent = {
            "unused_content_rate": (unused_num, unused_den, unused_actual, unused_status, unused_entities),
            "stale_content_rate": (stale_num, stale_den, stale_actual, stale_status, stale_entities),
            "orphaned_content_rate": (orphan_num, orphan_den, orphan_actual, orphan_status, orphan_entities),
            "individual_access_policy_violation_rate": (individual_num, individual_den, individual_actual, individual_status, individual_entities),
            "personal_workspace_sharing_rate": (share_num, share_den, share_actual, share_status, share_entities),
            "non_compliant_workspace_rate": (bad, compliance_den, compliance_actual, compliance_status, compliance_entities),
            "elevated_access_sprawl": (sprawl, elevated_den, elevated_actual, elevated_status, elevated_entities),
        }
        for kpi_id, (numerator, denominator, actual, status, entities) in independent.items():
            gold = gold_kpis[(run["assessment_date"], version, kpi_id)]
            gold_num_entities = {
                row["entity_id"]
                for row in gold_contrib
                if row["assessment_date"] == run["assessment_date"]
                and row["assessment_version"] == version
                and row["kpi_id"] == kpi_id
                and row["contribution_role"] == "numerator"
            }
            gold_den_entities = gold_num_entities | {
                row["entity_id"]
                for row in gold_contrib
                if row["assessment_date"] == run["assessment_date"]
                and row["assessment_version"] == version
                and row["kpi_id"] == kpi_id
                and row["contribution_role"] == "denominator"
            }
            actual_ok = (actual is None and gold.get("actual_value") is None) or (
                actual is not None and gold.get("actual_value") is not None and abs(float(actual) - float(gold.get("actual_value"))) <= TOLERANCE
            )
            entity_ok = entities["numerator"] == gold_num_entities and entities["denominator"] == gold_den_entities
            match = (
                int(gold.get("numerator") or 0) == int(numerator)
                and int(gold.get("denominator") or 0) == int(denominator)
                and gold.get("evidence_status") == status
                and actual_ok
                and entity_ok
            )
            record = {
                "assessment_date": run["assessment_date"],
                "assessment_version": version,
                "kpi_id": kpi_id,
                "independent_numerator": numerator,
                "independent_denominator": denominator,
                "independent_actual": actual,
                "independent_status": status,
                "gold_numerator": gold.get("numerator"),
                "gold_denominator": gold.get("denominator"),
                "gold_actual": gold.get("actual_value"),
                "gold_status": gold.get("evidence_status"),
                "entity_match": entity_ok,
                "match": match,
            }
            results.append(record)
            if not match:
                failures.append(record)
                if not entity_ok:
                    record["numerator_only_independent"] = sorted(entities["numerator"] - gold_num_entities)
                    record["numerator_only_gold"] = sorted(gold_num_entities - entities["numerator"])
                    record["denominator_only_independent"] = sorted(entities["denominator"] - gold_den_entities)
                    record["denominator_only_gold"] = sorted(gold_den_entities - entities["denominator"])
    payload = {
        "ok": not failures,
        "tolerance": TOLERANCE,
        "result_count": len(results),
        "failure_count": len(failures),
        "results": results,
        "failures": failures,
        "method": "Independently authored Silver v2 historical selection and KPI evaluation. Gold v2 transform modules were not imported.",
    }
    destination = PROJECT / "runtime" / "de07b1-independent-validation.json"
    destination.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"ok": payload["ok"], "result_count": payload["result_count"], "failure_count": payload["failure_count"]}, indent=2))
    if failures:
        print(json.dumps(failures[:8], indent=2, default=str))
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
