"""Gold v2 analytical transformations for the shared foundation and DE-07B domains."""

from __future__ import annotations

import ast
import json
from datetime import date, timedelta

from platform_intelligence.gold_v2 import (
    ANALYTICAL_CONTRACT_VERSION,
    ATTRIBUTION_RULE_VERSION,
    BUSINESS_RULE_VERSION,
    SCHEMA_VERSION,
    SILVER_SCHEMA_VERSION,
    SILVER_TRANSFORM_VERSION,
    TAXONOMY_VERSION,
    TRANSFORM_VERSION,
)
from platform_intelligence.gold_v2.identity import assessment_key, gold_key
from platform_intelligence.gold_v2.selection import (
    COMPLETE_STATUSES,
    FALLBACK_ACCESS_SOURCE,
    PREFERRED_ACCESS_SOURCE,
    coverage_complete,
    effective_on,
    eligible_rows,
    event_in_period,
    evidence_eligible,
    hours_between,
    latest_as_of,
    observation_age_days,
    observation_time,
    provenance_json,
)
from platform_intelligence.gold_v2.timeutil import date_text, end_of_day, parse_date, parse_timestamp

KPI_IDS = [
    "unused_content_rate",
    "stale_content_rate",
    "orphaned_content_rate",
    "individual_access_policy_violation_rate",
    "personal_workspace_sharing_rate",
    "non_compliant_workspace_rate",
    "elevated_access_sprawl",
]

INACTIVITY_BUCKETS = [
    ("le_30", 0, 30),
    ("d31_60", 31, 60),
    ("d61_90", 61, 90),
    ("d91_180", 91, 180),
    ("d181_365", 181, 365),
    ("gt_365", 366, None),
]


def _common(ctx: dict, run_id: str, baseline: str) -> dict:
    return {
        "assessment_key": ctx["assessment_key"],
        "assessment_date": ctx["assessment_date"],
        "assessment_version": ctx["assessment_version"],
        "evidence_cutoff": ctx["evidence_cutoff"],
        "evidence_baseline": baseline,
        "rule_version_id": BUSINESS_RULE_VERSION,
        "analytical_contract_version": ANALYTICAL_CONTRACT_VERSION,
        "gold_run_id": run_id,
    }


def _ratio(numerator, denominator):
    if denominator in {None, 0, 0.0}:
        return None
    return numerator / denominator


def _tag_present(tags, required: str) -> bool | None:
    if tags in {None, ""}:
        return False
    text = str(tags)
    if required in text:
        return True
    try:
        parsed = ast.literal_eval(text)
        if isinstance(parsed, dict):
            return parsed.get("displayName") == required or parsed.get("name") == required
        if isinstance(parsed, list):
            return any(
                (item.get("displayName") == required or item.get("name") == required) if isinstance(item, dict) else item == required
                for item in parsed
            )
    except (ValueError, SyntaxError):
        return required in text
    return False


def _provenance_fields(row: dict) -> dict:
    provenance = row.get("_attribute_provenance") or {}
    carried = any(item.get("carried_forward") for item in provenance.values())
    statuses = {item.get("confirmation_status") for item in provenance.values()}
    if statuses and statuses <= {"confirmed", "confirmed_null"}:
        confirmation = "confirmed"
    elif carried:
        confirmation = "last_known"
    elif "unknown" in statuses:
        confirmation = "unknown"
    else:
        confirmation = "last_known" if provenance else "unknown"
    reasons = sorted({item.get("selection_reason") for item in provenance.values() if item.get("selection_reason")})
    return {
        "selection_reason": ",".join(reasons) if reasons else "latest_eligible_observation",
        "attribute_carried_forward": carried,
        "attribute_confirmation_status": confirmation,
        "attribute_provenance": provenance_json(provenance),
    }


def _source_id(row: dict, temporal_row: dict | None) -> str | None:
    return row.get("source_id") or (temporal_row or {}).get("source_id")


def _completeness(row: dict, temporal_row: dict | None) -> str:
    return str(row.get("completeness_status") or (temporal_row or {}).get("completeness_status") or "unknown")


def _bucket(days: int | None) -> str | None:
    if days is None:
        return None
    for key, low, high in INACTIVITY_BUCKETS:
        if days >= low and (high is None or days <= high):
            return key
    return None


def load_assessments(config: dict) -> list[dict]:
    rows = []
    for run in config["assessment_runs"]:
        assessment_date = run["assessment_date"]
        version = run["assessment_version"]
        day = date.fromisoformat(assessment_date)
        period_start = day.replace(day=1).isoformat()
        rows.append(
            {
                "assessment_key": assessment_key(assessment_date, version),
                "assessment_date": assessment_date,
                "assessment_version": version,
                "measurement_period_start": period_start,
                "measurement_period_end": assessment_date,
                "evidence_cutoff": run["evidence_cutoff"],
                "is_restated": version.endswith("restated") or bool(run.get("restatement_reason")),
                "restatement_identity": run.get("restatement_reason"),
                "partial_period": assessment_date.endswith("-15") or assessment_date[8:] != "31" and assessment_date != "2026-06-30" and not assessment_date.endswith("-30"),
                "supersedes": run.get("supersedes"),
            }
        )
    for row in rows:
        day = date.fromisoformat(row["assessment_date"])
        next_day = day + timedelta(days=1)
        row["partial_period"] = next_day.month == day.month
    return rows


def _policy_document(tables: dict) -> dict:
    rows = tables.get("governance_policy") or []
    if not rows:
        return {}
    document = rows[0].get("policy_document")
    if isinstance(document, dict):
        return document
    if isinstance(document, str) and document:
        return json.loads(document)
    return {}


def build_tables(silver: dict, config: dict, baseline: str, run_id: str) -> dict[str, list[dict]]:
    tables = silver["tables"]
    temporal = silver["temporal"]
    assessments = load_assessments(config)
    policy = _policy_document(tables)
    unused_days = int(config.get("unused_observation_days") or policy.get("unused_observation_days") or 90)
    access_limit = float(config.get("access_missing_limit") or 0.10)
    max_direct = int(policy.get("max_direct_users") or 0)
    required_tag = policy.get("required_workspace_tag") or ""

    workspace_ids = {row["workspace_key"]: row["workspace_id"] for row in tables["workspace"]}
    report_ids = {row["report_key"]: row["report_id"] for row in tables["report"]}
    model_ids = {row["model_key"]: row["model_id"] for row in tables["semantic_model"]}
    principal_ids = {row["principal_key"]: row for row in tables["directory_principal"]}
    capacity_ids = {row["capacity_key"]: row["capacity_id"] for row in tables["capacity"]}
    gateway_ids = {row["gateway_key"]: row["gateway_id"] for row in tables["gateway"]}

    events_by_id = {row["activity_event_id"]: row for row in tables["activity_event"]}
    class_by_event = {row["activity_event_id"]: row for row in tables["activity_classification"]}

    out: dict[str, list[dict]] = {name: [] for name in [
        "gold_assessment_context",
        "gold_date",
        "gold_transformation_run",
        "gold_business_rule_version",
        "dim_workspace_as_of",
        "dim_content_as_of",
        "dim_semantic_model_as_of",
        "dim_principal_as_of",
        "dim_capacity_as_of",
        "dim_gateway_as_of",
        "fact_content_lifecycle",
        "fact_content_inactivity",
        "fact_activity_attribution",
        "fact_ownership_state",
        "fact_workspace_access_state",
        "fact_item_permission_state",
        "fact_governance_exception",
        "fact_approved_external_admin",
        "fact_workspace_governance_classification",
        "fact_freshness_requirement",
        "fact_model_refresh_state",
        "fact_evidence_sufficiency",
        "fact_assessment_kpi",
        "fact_kpi_contribution",
        "vw_content_inactivity_distribution",
        "vw_unused_content_investigation",
        "vw_orphaned_content",
        "vw_workspace_access",
        "vw_governance_exceptions",
        "vw_stale_models_and_reports",
    ]}

    start = date.fromisoformat(config.get("evidence_start") or "2026-04-01")
    end = date.fromisoformat(config.get("evidence_end") or "2026-12-15")
    cursor = start
    while cursor <= end:
        out["gold_date"].append(
            {
                "date_key": cursor.isoformat(),
                "calendar_date": cursor.isoformat(),
                "year": cursor.year,
                "month": cursor.month,
                "day": cursor.day,
                "iso_week": cursor.isocalendar()[1],
            }
        )
        cursor += timedelta(days=1)

    out["gold_business_rule_version"].append(
        {
            "rule_version_id": BUSINESS_RULE_VERSION,
            "policy_version": policy.get("version") or config.get("policy_version"),
            "unused_definition_version": config.get("unused_definition_version"),
            "taxonomy_version": TAXONOMY_VERSION,
            "attribution_rule_version": ATTRIBUTION_RULE_VERSION,
            "analytical_contract_version": ANALYTICAL_CONTRACT_VERSION,
            "unused_observation_days": unused_days,
            "access_missing_limit": access_limit,
            "max_direct_users": max_direct,
            "required_workspace_tag": required_tag,
        }
    )

    coverage_rows = tables["activity_coverage_period"]

    for ctx in assessments:
        common = _common(ctx, run_id, baseline)
        assessment = date.fromisoformat(ctx["assessment_date"])
        cutoff = ctx["evidence_cutoff"]
        as_of = end_of_day(assessment)

        out["gold_assessment_context"].append(
            {
                **{key: ctx[key] for key in [
                    "assessment_key",
                    "assessment_date",
                    "assessment_version",
                    "measurement_period_start",
                    "measurement_period_end",
                    "evidence_cutoff",
                    "restatement_identity",
                    "is_restated",
                    "partial_period",
                ]},
                "evidence_baseline": baseline,
                "rule_version_id": BUSINESS_RULE_VERSION,
                "analytical_contract_version": ANALYTICAL_CONTRACT_VERSION,
                "gold_schema_version": SCHEMA_VERSION,
                "silver_schema_version": SILVER_SCHEMA_VERSION,
                "silver_transform_version": SILVER_TRANSFORM_VERSION,
                "attribution_rule_version": ATTRIBUTION_RULE_VERSION,
                "taxonomy_version": TAXONOMY_VERSION,
                "gold_run_id": run_id,
                "evidence_status": "available",
            }
        )

        workspaces_as_of = latest_as_of(
            tables["workspace_observation"],
            temporal,
            "workspace_key",
            assessment,
            cutoff,
            prefer_source="fabric.admin_workspaces",
            observation_table="workspace_observation",
        )
        reports_as_of = latest_as_of(tables["report_observation"], temporal, "report_key", assessment, cutoff, observation_table="report_observation")
        models_as_of = latest_as_of(tables["semantic_model_observation"], temporal, "model_key", assessment, cutoff, observation_table="semantic_model_observation")
        principals_as_of = latest_as_of(tables["directory_principal_observation"], temporal, "principal_key", assessment, cutoff, observation_table="directory_principal_observation")
        capacities_as_of = latest_as_of(tables["capacity_observation"], temporal, "capacity_key", assessment, cutoff, observation_table="capacity_observation")
        gateways_as_of = latest_as_of(tables["gateway_observation"], temporal, "gateway_key", assessment, cutoff, observation_table="gateway_observation")

        workspace_dim = {}
        for key, row in workspaces_as_of.items():
            workspace_id = workspace_ids.get(key) or row.get("workspace_id")
            temporal_row = temporal.get(row.get("source_observation_id") or "")
            if row.get("workspace_type") in {None, ""}:
                classification = "unknown"
            elif row.get("workspace_type") == "Personal":
                classification = "personal"
            else:
                classification = "shared"
            if row.get("workspace_state") == "Deleted":
                classification = "deleted"
            dim = {
                **common,
                "workspace_as_of_id": gold_key(ctx["assessment_key"], workspace_id),
                "workspace_id": workspace_id,
                "workspace_key": key,
                "workspace_name": row.get("workspace_name"),
                "workspace_type": row.get("workspace_type"),
                "workspace_state": row.get("workspace_state"),
                "workspace_classification": classification,
                "capacity_id": row.get("capacity_id"),
                "workspace_tags": row.get("workspace_tags"),
                "required_tag_present": _tag_present(row.get("workspace_tags"), required_tag) if required_tag else None,
                "source_observation_id": row.get("source_observation_id"),
                "source_observation_time": observation_time(row, temporal_row),
                "evidence_availability_at": row.get("evidence_availability_at"),
                "evidence_status": "available",
                "source_authority": "workspace_observation",
                **_provenance_fields(row),
            }
            out["dim_workspace_as_of"].append(dim)
            workspace_dim[workspace_id] = dim

        report_dim = {}
        for key, row in reports_as_of.items():
            report_id = report_ids.get(key)
            workspace_id = workspace_ids.get(row.get("workspace_key"))
            temporal_row = temporal.get(row.get("source_observation_id") or "")
            dim = {
                **common,
                "content_as_of_id": gold_key(ctx["assessment_key"], report_id),
                "report_id": report_id,
                "report_key": key,
                "report_name": row.get("report_name"),
                "workspace_id": workspace_id,
                "dataset_id": row.get("dataset_id"),
                "dataset_workspace_id": row.get("dataset_workspace_id"),
                "source_observation_id": row.get("source_observation_id"),
                "source_observation_time": observation_time(row, temporal_row),
                "evidence_status": "available" if report_id else "insufficient",
                **_provenance_fields(row),
            }
            out["dim_content_as_of"].append(dim)
            if report_id:
                report_dim[report_id] = dim

        model_dim = {}
        for key, row in models_as_of.items():
            model_id = model_ids.get(key)
            workspace_id = workspace_ids.get(row.get("workspace_key"))
            temporal_row = temporal.get(row.get("source_observation_id") or "")
            dim = {
                **common,
                "model_as_of_id": gold_key(ctx["assessment_key"], model_id),
                "model_id": model_id,
                "model_key": key,
                "model_name": row.get("model_name"),
                "workspace_id": workspace_id,
                "is_refreshable": row.get("is_refreshable"),
                "target_storage_mode": row.get("target_storage_mode"),
                "source_observation_id": row.get("source_observation_id"),
                "source_observation_time": observation_time(row, temporal_row),
                "evidence_status": "available" if model_id else "insufficient",
                **_provenance_fields(row),
            }
            out["dim_semantic_model_as_of"].append(dim)
            if model_id:
                model_dim[model_id] = dim

        principal_dim = {}
        for key, row in principals_as_of.items():
            identity = principal_ids.get(key) or {}
            principal_id = identity.get("principal_id")
            dim = {
                **common,
                "principal_as_of_id": gold_key(ctx["assessment_key"], principal_id),
                "principal_id": principal_id,
                "principal_key": key,
                "principal_type": identity.get("principal_type"),
                "display_name": row.get("display_name"),
                "user_type": row.get("user_type"),
                "account_enabled": row.get("account_enabled"),
                "source_observation_id": row.get("source_observation_id"),
                "evidence_status": "available" if principal_id else "insufficient",
                **_provenance_fields(row),
            }
            out["dim_principal_as_of"].append(dim)
            if principal_id:
                principal_dim[principal_id] = dim

        for key, row in capacities_as_of.items():
            capacity_id = capacity_ids.get(key)
            out["dim_capacity_as_of"].append(
                {
                    **common,
                    "capacity_as_of_id": gold_key(ctx["assessment_key"], capacity_id),
                    "capacity_id": capacity_id,
                    "capacity_key": key,
                    "capacity_name": row.get("capacity_name"),
                    "sku_name": row.get("sku_name"),
                    "capacity_state": row.get("capacity_state"),
                    "evidence_status": "available",
                    **_provenance_fields(row),
                }
            )
        for key, row in gateways_as_of.items():
            gateway_id = gateway_ids.get(key)
            out["dim_gateway_as_of"].append(
                {
                    **common,
                    "gateway_as_of_id": gold_key(ctx["assessment_key"], gateway_id),
                    "gateway_id": gateway_id,
                    "gateway_key": key,
                    "gateway_name": row.get("gateway_name"),
                    "gateway_status": row.get("gateway_status"),
                    "evidence_status": "available",
                    **_provenance_fields(row),
                }
            )

        lifecycle_rows = []
        for row in tables["content_lifecycle_observation"]:
            temporal_row = temporal.get(row.get("source_observation_id") or "")
            observed = observation_time(row, temporal_row)
            if not evidence_eligible(row.get("evidence_availability_at"), observed, cutoff):
                continue
            if not effective_on(row.get("effective_from") or row.get("created_at"), row.get("effective_to"), assessment):
                continue
            created_day = parse_date(row.get("created_at"))
            if created_day and created_day > assessment:
                continue
            lifecycle_rows.append(row)
        lifecycle_by_id = {}
        for row in lifecycle_rows:
            current = lifecycle_by_id.get(row["artifact_id"])
            if current is None or str(row.get("effective_from") or "") >= str(current.get("effective_from") or ""):
                lifecycle_by_id[row["artifact_id"]] = row

        shared_ids = {
            workspace_id
            for workspace_id, dim in workspace_dim.items()
            if dim["workspace_classification"] == "shared"
        }
        personal_ids = {
            workspace_id
            for workspace_id, dim in workspace_dim.items()
            if dim["workspace_classification"] == "personal"
        }

        content_items = []
        for report_id, dim in report_dim.items():
            content_items.append(("report", report_id, dim.get("workspace_id"), dim.get("report_name")))
        for model_id, dim in model_dim.items():
            content_items.append(("semantic_model", model_id, dim.get("workspace_id"), dim.get("model_name")))

        window_start = assessment - timedelta(days=unused_days - 1)
        coverage_by_day = {}
        for row in coverage_rows:
            day = date_text(row.get("activity_date"))
            temporal_row = temporal.get(row.get("source_observation_id") or "")
            observed = day
            available = row.get("available_at") or row.get("evidence_availability_at")
            if not evidence_eligible(available, observed, cutoff):
                continue
            coverage_by_day[day] = row
        coverage_ok_90 = coverage_complete(coverage_by_day, window_start, assessment)

        eligible_events = []
        for event in tables["activity_event"]:
            temporal_row = temporal.get(event.get("source_observation_id") or "")
            observed = event.get("event_at") or observation_time(event, temporal_row)
            if not evidence_eligible(event.get("evidence_availability_at"), observed, cutoff):
                continue
            if not event_in_period(event.get("event_at"), assessment):
                continue
            eligible_events.append(event)
        eligible_event_ids = {row["activity_event_id"] for row in eligible_events}

        attribution_rows = []
        seen_consumption = set()
        unresolved_models = set()
        unresolved_reports = set()
        last_consumption: dict[tuple[str, str], str] = {}
        for row in tables["activity_attribution"]:
            if row.get("activity_event_id") not in eligible_event_ids:
                continue
            event = events_by_id.get(row["activity_event_id"]) or {}
            classification = class_by_event.get(row["activity_event_id"]) or {}
            counts = bool(row.get("counts_as_consumption"))
            kind = row.get("attribution_kind")
            consumption_eligible = counts and kind not in {"competing_structural_binding", "missing_historical_binding"} and row.get("resolution_status") == "resolved"
            target = row.get("target_artifact_id")
            item_type = None
            if kind in {"direct_report"}:
                item_type = "report"
            elif kind in {"event_level_model", "indirect_model", "direct_model"}:
                item_type = "semantic_model"
            if row.get("resolution_status") != "resolved" or kind == "missing_historical_binding":
                if event.get("report_id"):
                    unresolved_reports.add(event.get("report_id"))
                if event.get("model_id"):
                    unresolved_models.add(event.get("model_id"))
            dedupe_key = (row.get("activity_event_id"), target, item_type)
            if consumption_eligible and target and item_type:
                if dedupe_key in seen_consumption:
                    consumption_eligible = False
                else:
                    seen_consumption.add(dedupe_key)
                    stamp = event.get("event_at")
                    current = last_consumption.get((item_type, target))
                    if stamp and (current is None or str(stamp) > str(current)):
                        last_consumption[(item_type, target)] = stamp
            fact = {
                **common,
                "attribution_fact_id": gold_key(ctx["assessment_key"], row.get("attribution_id")),
                "activity_event_id": row.get("activity_event_id"),
                "event_at": event.get("event_at"),
                "operation_name": event.get("operation_name") or row.get("source_operation"),
                "activity_category": classification.get("activity_category"),
                "target_artifact_id": target,
                "attribution_kind": kind,
                "attribution_method": row.get("attribution_method"),
                "resolution_status": row.get("resolution_status"),
                "counts_as_consumption": counts,
                "consumption_eligible": consumption_eligible,
                "unresolved_reason": row.get("unresolved_reason"),
                "conflict_status": row.get("conflict_status"),
                "attribution_rule_version": row.get("attribution_rule_version") or ATTRIBUTION_RULE_VERSION,
                "taxonomy_version": row.get("taxonomy_version") or TAXONOMY_VERSION,
                "source_observation_id": row.get("source_observation_id"),
                "evidence_availability_at": row.get("evidence_availability_at"),
            }
            attribution_rows.append(fact)
            out["fact_activity_attribution"].append(fact)

        inactivity_rows = []
        lifecycle_facts = []
        for item_type, artifact_id, workspace_id, _name in content_items:
            life = lifecycle_by_id.get(artifact_id)
            workspace = workspace_dim.get(workspace_id) or {}
            created = None if not life else life.get("created_at")
            deleted = None if not life else life.get("deleted_at")
            created_day = parse_date(created)
            deleted_day = parse_date(deleted)
            historically_eligible = True
            exclusion = None
            lifecycle_status = "unknown"
            evidence_class = "unknown_lifecycle_state"
            if life is None:
                historically_eligible = False
                exclusion = "missing_lifecycle_evidence"
                evidence_status = "insufficient"
            else:
                evidence_status = "available"
                if created:
                    evidence_class = "explicit_creation"
                else:
                    evidence_class = "unknown_creation"
                if deleted_day and deleted_day <= assessment:
                    lifecycle_status = "deleted"
                    historically_eligible = False
                    exclusion = "historically_deleted"
                    evidence_class = "explicit_deletion"
                else:
                    lifecycle_status = life.get("lifecycle_state") or "active"
            age = None if created_day is None else (assessment - created_day).days
            usage_eligible = bool(historically_eligible and workspace_id in shared_ids and item_type in {"report", "semantic_model"})
            ownership_eligible = usage_eligible
            fact = {
                **common,
                "lifecycle_fact_id": gold_key(ctx["assessment_key"], artifact_id, "lifecycle"),
                "artifact_id": artifact_id,
                "artifact_type": item_type,
                "workspace_id": workspace_id,
                "workspace_classification": workspace.get("workspace_classification"),
                "created_at": created,
                "created_at_evidence": "explicit_creation" if created else "unknown_creation",
                "deleted_at": deleted,
                "lifecycle_status": lifecycle_status,
                "lifecycle_evidence_class": evidence_class,
                "content_age_days": age,
                "historically_eligible": historically_eligible,
                "usage_eligible": usage_eligible,
                "ownership_eligible": ownership_eligible,
                "exclusion_reason": exclusion,
                "evidence_status": evidence_status,
                "source_authority": None if not life else life.get("source_authority"),
                "source_observation_id": None if not life else life.get("source_observation_id"),
            }
            lifecycle_facts.append(fact)
            out["fact_content_lifecycle"].append(fact)

            last = last_consumption.get((item_type, artifact_id))
            unresolved = artifact_id in (unresolved_reports if item_type == "report" else unresolved_models)
            inactivity_days = None
            lower_bound = None
            evidence_class_inact = "unknown"
            bucket = None
            usage = "insufficient_evidence"
            unused_flag = None
            unused_eligible = False
            reason = None
            inact_status = "available"
            last_day = parse_date(last) if last else None
            coverage_after = False
            reference_kind = "unknown"
            if last_day:
                coverage_after = coverage_complete(coverage_by_day, last_day, assessment)
                reference_kind = "last_qualifying_consumption"
                if coverage_after and not unresolved:
                    inactivity_days = (assessment - last_day).days
                    evidence_class_inact = "exact"
                    bucket = _bucket(inactivity_days)
                else:
                    lower_bound = (assessment - last_day).days
                    evidence_class_inact = "bounded"
            elif created_day is not None:
                coverage_after = coverage_complete(coverage_by_day, created_day, assessment)
                if coverage_after and not unresolved:
                    inactivity_days = age
                    evidence_class_inact = "exact"
                    bucket = _bucket(inactivity_days)
                    reference_kind = "creation"
                else:
                    evidence_class_inact = "unknown"
                    reference_kind = "unknown_creation_or_coverage"
            if not historically_eligible:
                usage = "outside_scope" if exclusion == "historically_deleted" else "insufficient_evidence"
                reason = exclusion
                inact_status = "not_applicable" if exclusion == "historically_deleted" else "insufficient"
            elif workspace_id not in shared_ids:
                usage = "outside_scope"
                reason = "outside_shared_workspace_scope"
                inact_status = "not_applicable"
            elif created_day is None:
                usage = "insufficient_evidence"
                reason = "missing_lifecycle_evidence"
                inact_status = "insufficient"
            elif age is not None and age < unused_days:
                usage = "new_content"
                reason = "new_content"
            elif not coverage_ok_90:
                usage = "insufficient_evidence"
                reason = "incomplete_activity_window"
                inact_status = "insufficient"
            elif unresolved and not last:
                usage = "insufficient_evidence"
                reason = "unresolved_attribution"
                inact_status = "insufficient"
            else:
                unused_eligible = True
                if last:
                    window_used = bool(last_day and window_start <= last_day <= assessment)
                    unused_flag = not window_used
                    usage = "eligible_unused" if unused_flag else "eligible_used"
                    reason = "no_qualifying_consumption" if unused_flag else "qualifying_consumption"
                else:
                    unused_flag = True
                    usage = "eligible_unused"
                    reason = "no_qualifying_consumption"
            inactivity = {
                **common,
                "inactivity_fact_id": gold_key(ctx["assessment_key"], artifact_id, "inactivity"),
                "artifact_id": artifact_id,
                "item_type": item_type,
                "workspace_id": workspace_id,
                "created_at": created,
                "content_age_days": age,
                "last_qualifying_consumption_at": last,
                "activity_coverage_start": window_start.isoformat(),
                "activity_coverage_end": assessment.isoformat(),
                "coverage_complete_90d": coverage_ok_90,
                "coverage_complete_after_consumption": coverage_after,
                "unresolved_attribution_exposure": unresolved,
                "inactivity_days": inactivity_days,
                "inactivity_lower_bound_days": lower_bound,
                "inactivity_evidence_classification": evidence_class_inact,
                "inactivity_bucket": bucket if evidence_class_inact == "exact" else None,
                "inactivity_reference_kind": reference_kind,
                "usage_classification": usage,
                "unused_90d_flag": unused_flag,
                "unused_kpi_eligible": unused_eligible,
                "evidence_status": inact_status,
                "reason_code": reason,
            }
            inactivity_rows.append(inactivity)
            out["fact_content_inactivity"].append(inactivity)

        owners_by_item: dict[str, list[dict]] = {}
        for row in tables["ownership_assignment"]:
            temporal_row = temporal.get(row.get("source_observation_id") or "")
            observed = observation_time(row, temporal_row)
            if not evidence_eligible(row.get("evidence_availability_at"), observed, cutoff):
                continue
            if not effective_on(row.get("effective_from"), row.get("effective_to"), assessment):
                continue
            owners_by_item.setdefault(row["artifact_id"], []).append(row)

        ownership_summary = {}
        for item_type, artifact_id, workspace_id, _name in content_items:
            owners = owners_by_item.get(artifact_id) or []
            eligible = workspace_id in shared_ids and any(
                fact["artifact_id"] == artifact_id and fact["historically_eligible"] for fact in lifecycle_facts
            )
            if not owners:
                classification = "unknown_ownership"
                summary = {
                    "ownership_classification": classification,
                    "official_valid_owner": False,
                    "confirmed_orphaned": False,
                    "unknown_ownership": True,
                    "no_active_employee_owner": True,
                    "approved_non_person_owner": False,
                    "evidence_status": "insufficient",
                    "owner_count": 0,
                }
                out["fact_ownership_state"].append(
                    {
                        **common,
                        "ownership_fact_id": gold_key(ctx["assessment_key"], artifact_id, "missing"),
                        "artifact_id": artifact_id,
                        "item_type": item_type,
                        "workspace_id": workspace_id,
                        "owner_principal_id": None,
                        "owner_kind": None,
                        "owner_status": None,
                        "ownership_role": None,
                        "effective_from": None,
                        "effective_to": None,
                        "approval_status": None,
                        **{k: summary[k] for k in [
                            "ownership_classification",
                            "official_valid_owner",
                            "confirmed_orphaned",
                            "unknown_ownership",
                            "no_active_employee_owner",
                            "approved_non_person_owner",
                            "evidence_status",
                        ]},
                        "source_authority": "supplementary.ownership_registry",
                        "source_observation_id": None,
                    }
                )
            else:
                valid = False
                unresolved_owner = False
                invalid_only = True
                active_employee = False
                non_person = False
                for owner in owners:
                    kind = owner.get("owner_kind")
                    status = owner.get("owner_status")
                    owner_valid = status == "active" and kind in {"user", "service", "group"}
                    owner_invalid = status in {"departed", "disabled", "absent"} or kind == "none"
                    if owner_valid:
                        valid = True
                        invalid_only = False
                    elif not owner_invalid:
                        unresolved_owner = True
                        invalid_only = False
                    if kind == "user" and status == "active":
                        active_employee = True
                    if kind in {"service", "group"} and status == "active":
                        non_person = True
                    out["fact_ownership_state"].append(
                        {
                            **common,
                            "ownership_fact_id": gold_key(ctx["assessment_key"], owner.get("ownership_assignment_id")),
                            "artifact_id": artifact_id,
                            "item_type": item_type,
                            "workspace_id": workspace_id,
                            "owner_principal_id": owner.get("owner_principal_id"),
                            "owner_kind": kind,
                            "owner_status": status,
                            "ownership_role": owner.get("ownership_role"),
                            "effective_from": date_text(owner.get("effective_from")),
                            "effective_to": date_text(owner.get("effective_to")),
                            "approval_status": owner.get("approval_status"),
                            "ownership_classification": None,
                            "official_valid_owner": owner_valid,
                            "confirmed_orphaned": False,
                            "unknown_ownership": False,
                            "no_active_employee_owner": not active_employee,
                            "approved_non_person_owner": kind in {"service", "group"} and status == "active",
                            "evidence_status": "available",
                            "source_authority": owner.get("source_authority"),
                            "source_observation_id": owner.get("source_observation_id"),
                        }
                    )
                if valid and active_employee:
                    classification = "valid_active_employee"
                elif valid and non_person:
                    classification = "valid_approved_non_person"
                elif unresolved_owner:
                    classification = "unknown_ownership"
                elif invalid_only:
                    classification = "confirmed_orphaned"
                else:
                    classification = "unknown_ownership"
                summary = {
                    "ownership_classification": classification,
                    "official_valid_owner": valid,
                    "confirmed_orphaned": classification == "confirmed_orphaned",
                    "unknown_ownership": classification == "unknown_ownership",
                    "no_active_employee_owner": not active_employee,
                    "approved_non_person_owner": non_person and not active_employee,
                    "evidence_status": "insufficient" if classification == "unknown_ownership" else "available",
                    "owner_count": len(owners),
                }
                for row in out["fact_ownership_state"]:
                    if row["assessment_key"] == ctx["assessment_key"] and row["artifact_id"] == artifact_id:
                        row["ownership_classification"] = classification
                        row["confirmed_orphaned"] = summary["confirmed_orphaned"]
                        row["unknown_ownership"] = summary["unknown_ownership"]
                        row["no_active_employee_owner"] = summary["no_active_employee_owner"]
            ownership_summary[artifact_id] = {**summary, "item_type": item_type, "workspace_id": workspace_id, "eligible": eligible}

        access_groups: dict[tuple, list[dict]] = {}
        access_meta: dict[tuple, dict] = {}
        for row in tables["workspace_role_assignment"]:
            temporal_row = temporal.get(row.get("source_observation_id") or "")
            observed = observation_time(row, temporal_row)
            if not evidence_eligible(row.get("evidence_availability_at"), observed, cutoff):
                continue
            if observed and parse_date(observed) and parse_date(observed) > assessment:
                continue
            workspace_id = workspace_ids.get(row.get("workspace_key"))
            stamp = str(observed or "")
            source_id = _source_id(row, temporal_row) or PREFERRED_ACCESS_SOURCE
            key = (workspace_id, stamp, source_id)
            access_groups.setdefault(key, []).append(row)
            access_meta[key] = {
                "observed": observed,
                "source_id": source_id,
                "completeness": _completeness(row, temporal_row),
                "available": row.get("evidence_availability_at") or (temporal_row or {}).get("evidence_availability_at"),
                "observation_id": row.get("source_observation_id"),
            }
        completeness_by_workspace: dict[str, list[dict]] = {}
        for row in tables.get("completeness_record") or []:
            if row.get("scope_kind") not in {"resource", "relationship"}:
                continue
            temporal_row = temporal.get(row.get("source_observation_id") or "")
            observed = observation_time(row, temporal_row)
            if not evidence_eligible(row.get("evidence_availability_at"), observed, cutoff):
                continue
            if observed and parse_date(observed) and parse_date(observed) > assessment:
                continue
            completeness_by_workspace.setdefault(row.get("scope_key"), []).append({**row, "_observed": observed, "_source_id": _source_id(row, temporal_row)})

        def _pick_collection(workspace_id: str, require_assessment_date: bool) -> dict | None:
            candidates = []
            for (ws, stamp, source_id), rows in access_groups.items():
                if ws != workspace_id:
                    continue
                observed_day = parse_date(stamp)
                if require_assessment_date and observed_day != assessment:
                    continue
                preference = 2 if source_id == PREFERRED_ACCESS_SOURCE else (1 if source_id == FALLBACK_ACCESS_SOURCE else 0)
                candidates.append((stamp, preference, source_id, rows, access_meta[(ws, stamp, source_id)]))
            empty_candidates = []
            for item in completeness_by_workspace.get(workspace_id) or []:
                observed_day = parse_date(item.get("_observed"))
                if require_assessment_date and observed_day != assessment:
                    continue
                if item.get("completeness_status") not in {"complete_empty", "unauthorized", "failed", "missing", "partial"}:
                    continue
                preference = 2 if item.get("_source_id") == PREFERRED_ACCESS_SOURCE else 1
                empty_candidates.append((str(item.get("_observed") or ""), preference, item))
            if not candidates and not empty_candidates:
                return None
            if candidates:
                chosen = sorted(candidates, key=lambda item: (item[0], item[1], item[2]), reverse=True)[0]
                return {
                    "kind": "assignments",
                    "rows": chosen[3],
                    "observed": chosen[4]["observed"],
                    "source_id": chosen[2],
                    "completeness": chosen[4]["completeness"],
                    "available": chosen[4]["available"],
                    "observation_id": chosen[4]["observation_id"],
                }
            chosen_empty = sorted(empty_candidates, key=lambda item: (item[0], item[1]), reverse=True)[0][2]
            return {
                "kind": "empty_or_unavailable",
                "rows": [],
                "observed": chosen_empty.get("_observed"),
                "source_id": chosen_empty.get("_source_id"),
                "completeness": chosen_empty.get("completeness_status"),
                "available": chosen_empty.get("evidence_availability_at"),
                "observation_id": chosen_empty.get("source_observation_id"),
            }

        access_present = set()
        access_rows_selected = []
        last_known_by_ws = {}
        confirmed_by_ws = {}
        for workspace_id, dim in workspace_dim.items():
            last_known = _pick_collection(workspace_id, False)
            confirmed = _pick_collection(workspace_id, True)
            last_known_by_ws[workspace_id] = last_known
            confirmed_by_ws[workspace_id] = confirmed
            confirmed_complete = bool(
                confirmed
                and confirmed.get("completeness") in COMPLETE_STATUSES
                and confirmed.get("kind") in {"assignments", "empty_or_unavailable"}
                and confirmed.get("completeness") != "partial"
            )
            if confirmed_complete and confirmed.get("completeness") in COMPLETE_STATUSES:
                access_present.add(workspace_id)
            collections = []
            if last_known:
                collections.append(("last_known", last_known, False, confirmed_complete and last_known.get("observation_id") == (confirmed or {}).get("observation_id")))
            if confirmed and (not last_known or confirmed.get("observation_id") != last_known.get("observation_id")):
                collections.append(("assessment_confirmed", confirmed, True, True))
            if not collections:
                out["fact_workspace_access_state"].append(
                    {
                        **common,
                        "access_fact_id": gold_key(ctx["assessment_key"], workspace_id, "missing_access"),
                        "workspace_id": workspace_id,
                        "principal_id": None,
                        "principal_type": None,
                        "workspace_role": None,
                        "assignment_type": "missing_extract",
                        "direct_assignment": False,
                        "source_observation_id": None,
                        "source_observation_time": None,
                        "assignment_completeness": "missing",
                        "evidence_status": "unavailable",
                        "assessment_timestamp": ctx["assessment_date"],
                        "evidence_availability_at": None,
                        "effective_start": None,
                        "effective_end": None,
                        "observation_age_days": None,
                        "last_known_state": False,
                        "assessment_confirmed_state": False,
                        "assessment_evidence_status": "missing",
                        "assessment_eligibility": False,
                        "selection_reason": "no_eligible_access_observation",
                        "completeness_status": "missing",
                        "evidence_insufficiency_reason": "missing_access_extract",
                    }
                )
                continue
            if last_known and not confirmed_complete:
                out["fact_workspace_access_state"].append(
                    {
                        **common,
                        "access_fact_id": gold_key(ctx["assessment_key"], workspace_id, "unconfirmed_assessment_access"),
                        "workspace_id": workspace_id,
                        "principal_id": None,
                        "principal_type": None,
                        "workspace_role": None,
                        "assignment_type": "missing_assessment_extract",
                        "direct_assignment": False,
                        "source_observation_id": None if not confirmed else confirmed.get("observation_id"),
                        "source_observation_time": None if not last_known else last_known.get("observed"),
                        "assignment_completeness": "missing",
                        "evidence_status": "unavailable",
                        "assessment_timestamp": ctx["assessment_date"],
                        "evidence_availability_at": None if not last_known else last_known.get("available"),
                        "effective_start": None,
                        "effective_end": None,
                        "observation_age_days": observation_age_days(None if not last_known else last_known.get("observed"), assessment),
                        "last_known_state": True,
                        "assessment_confirmed_state": False,
                        "assessment_evidence_status": "unconfirmed",
                        "assessment_eligibility": False,
                        "selection_reason": "last_known_observation_does_not_confirm_assessment_state",
                        "completeness_status": None if not last_known else last_known.get("completeness"),
                        "evidence_insufficiency_reason": "missing_assessment_date_access_extract",
                    }
                )
            for role_name, collection, is_confirmed_collection, also_confirmed in collections:
                rows = collection.get("rows") or []
                confirmed_flag = bool(confirmed_complete and (is_confirmed_collection or also_confirmed or collection.get("observation_id") == (confirmed or {}).get("observation_id")))
                if not rows:
                    fact = {
                        **common,
                        "access_fact_id": gold_key(ctx["assessment_key"], workspace_id, role_name, collection.get("observation_id") or "empty"),
                        "workspace_id": workspace_id,
                        "principal_id": None,
                        "principal_type": None,
                        "workspace_role": None,
                        "assignment_type": "complete_empty" if collection.get("completeness") == "complete_empty" else collection.get("completeness") or "unavailable",
                        "direct_assignment": False,
                        "source_observation_id": collection.get("observation_id"),
                        "source_observation_time": collection.get("observed"),
                        "assignment_completeness": collection.get("completeness"),
                        "evidence_status": "available" if collection.get("completeness") == "complete_empty" else "unavailable",
                        "assessment_timestamp": ctx["assessment_date"],
                        "evidence_availability_at": collection.get("available"),
                        "effective_start": None,
                        "effective_end": None,
                        "observation_age_days": observation_age_days(collection.get("observed"), assessment),
                        "last_known_state": role_name == "last_known" or collection.get("observation_id") == (last_known or {}).get("observation_id"),
                        "assessment_confirmed_state": confirmed_flag,
                        "assessment_evidence_status": "confirmed" if confirmed_flag else "unconfirmed",
                        "assessment_eligibility": confirmed_flag,
                        "selection_reason": "assessment_date_complete_empty" if collection.get("completeness") == "complete_empty" and confirmed_flag else "last_known_or_unavailable_collection",
                        "completeness_status": collection.get("completeness"),
                        "evidence_insufficiency_reason": None if confirmed_flag else "assessment_access_not_confirmed",
                    }
                    out["fact_workspace_access_state"].append(fact)
                    if confirmed_flag:
                        access_rows_selected.append(fact)
                    continue
                for row in rows:
                    temporal_row = temporal.get(row.get("source_observation_id") or "")
                    observed = observation_time(row, temporal_row)
                    fact = {
                        **common,
                        "access_fact_id": gold_key(ctx["assessment_key"], row.get("role_assignment_id"), role_name),
                        "workspace_id": workspace_id,
                        "principal_id": row.get("principal_id"),
                        "principal_type": row.get("principal_type"),
                        "workspace_role": row.get("workspace_role"),
                        "assignment_type": "workspace_role",
                        "direct_assignment": row.get("principal_type") == "User",
                        "source_observation_id": row.get("source_observation_id"),
                        "source_observation_time": observed,
                        "assignment_completeness": row.get("completeness_status") or collection.get("completeness") or "complete",
                        "evidence_status": "available",
                        "assessment_timestamp": ctx["assessment_date"],
                        "evidence_availability_at": row.get("evidence_availability_at") or collection.get("available"),
                        "effective_start": None,
                        "effective_end": None,
                        "observation_age_days": observation_age_days(observed, assessment),
                        "last_known_state": collection.get("observation_id") == (last_known or {}).get("observation_id"),
                        "assessment_confirmed_state": confirmed_flag,
                        "assessment_evidence_status": "confirmed" if confirmed_flag else "last_known_unconfirmed",
                        "assessment_eligibility": confirmed_flag,
                        "selection_reason": "assessment_date_complete_snapshot" if confirmed_flag else "latest_eligible_observation_last_known",
                        "completeness_status": collection.get("completeness"),
                        "evidence_insufficiency_reason": None if confirmed_flag else "missing_assessment_date_access_extract",
                    }
                    out["fact_workspace_access_state"].append(fact)
                    if confirmed_flag:
                        access_rows_selected.append(fact)

        permission_rows = []
        permission_items = set()
        empty_permission_items = set()
        permission_candidates = []
        latest_permission_stamp: dict[str, str] = {}
        for row in tables["artifact_permission_assignment"]:
            temporal_row = temporal.get(row.get("source_observation_id") or "")
            observed = observation_time(row, temporal_row)
            if not evidence_eligible(row.get("evidence_availability_at"), observed, cutoff):
                continue
            if observed and parse_date(observed) and parse_date(observed) > assessment:
                continue
            if not effective_on(row.get("effective_from") or "2026-04-01", row.get("effective_to"), assessment):
                continue
            permission_candidates.append((row, observed))
            artifact_key = row.get("artifact_key") or ""
            stamp = str(observed or "")
            if stamp >= latest_permission_stamp.get(artifact_key, ""):
                latest_permission_stamp[artifact_key] = stamp
        for row, observed in permission_candidates:
            artifact_key = row.get("artifact_key") or ""
            if str(observed or "") != latest_permission_stamp.get(artifact_key, "") and observed:
                continue
            artifact_id = None
            artifact_key = row.get("artifact_key")
            for report in tables["report"]:
                if report.get("artifact_key") == artifact_key or report.get("report_key") == artifact_key:
                    artifact_id = report.get("report_id")
                    break
            if artifact_id is None:
                for model in tables["semantic_model"]:
                    if model.get("artifact_key") == artifact_key or model.get("model_key") == artifact_key:
                        artifact_id = model.get("model_id")
                        break
            workspace_id = row.get("workspace_id") or workspace_ids.get(row.get("workspace_id"))
            observed_day = parse_date(observed)
            confirmed_permission = bool(observed_day == assessment and (row.get("completeness_status") in COMPLETE_STATUSES or row.get("observation_kind") == "empty"))
            fact = {
                **common,
                "permission_fact_id": gold_key(ctx["assessment_key"], row.get("permission_assignment_id")),
                "artifact_id": artifact_id,
                "workspace_id": workspace_id,
                "principal_id": row.get("principal_id"),
                "access_right": row.get("access_right"),
                "observation_kind": row.get("observation_kind"),
                "effective_from": date_text(row.get("effective_from")),
                "effective_to": date_text(row.get("effective_to")),
                "evidence_status": "complete_empty" if row.get("observation_kind") == "empty" else "available",
                "source_observation_id": row.get("source_observation_id"),
                "source_observation_time": observed,
                "last_known_state": True,
                "assessment_confirmed_state": confirmed_permission,
                "assessment_evidence_status": "confirmed" if confirmed_permission else "last_known",
                "selection_reason": "effective_dated_permission_last_known" if not confirmed_permission else "assessment_date_permission_observation",
                "completeness_status": row.get("completeness_status") or "complete",
            }
            permission_rows.append(fact)
            out["fact_item_permission_state"].append(fact)
            if artifact_id:
                permission_items.add(artifact_id)
                if row.get("observation_kind") == "empty":
                    empty_permission_items.add(artifact_id)

        exception_facts = []
        for row in tables["governance_exception"]:
            temporal_row = temporal.get(row.get("source_observation_id") or "")
            observed = observation_time(row, temporal_row)
            if not evidence_eligible(row.get("evidence_availability_at"), observed, cutoff):
                continue
            approval = row.get("approval_status")
            in_period = effective_on(row.get("effective_from"), row.get("effective_to"), assessment)
            applicable = False
            reason = "not_applicable"
            if approval in {None, "", "unknown"}:
                reason = "unknown_approval_status"
            elif approval != "approved":
                reason = f"approval_{approval}"
            elif not in_period:
                reason = "outside_effective_period"
            else:
                applicable = True
                reason = "approved_and_effective"
            fact = {
                **common,
                "exception_fact_id": gold_key(ctx["assessment_key"], row.get("exception_id")),
                "exception_id": row.get("exception_id"),
                "exception_type": row.get("exception_type"),
                "policy_id": row.get("policy_id"),
                "workspace_id": row.get("workspace_id"),
                "principal_id": row.get("principal_id"),
                "artifact_id": row.get("artifact_id"),
                "approval_status": approval,
                "effective_from": date_text(row.get("effective_from")),
                "effective_to": date_text(row.get("effective_to")),
                "applicable": applicable,
                "applicability_reason": reason,
                "source_authority": row.get("source_authority"),
                "evidence_status": "available" if approval not in {None, "", "unknown"} else "incomplete",
            }
            exception_facts.append(fact)
            out["fact_governance_exception"].append(fact)

        def exception_applies(workspace_id: str, exception_type: str) -> bool:
            return any(
                row["workspace_id"] == workspace_id and row["exception_type"] == exception_type and row["applicable"]
                for row in exception_facts
            )

        approved_admins = []
        registry_observations = []
        for row in tables["approved_external_admin"]:
            temporal_row = temporal.get(row.get("source_observation_id") or "")
            observed = observation_time(row, temporal_row)
            if not evidence_eligible(row.get("evidence_availability_at"), observed, cutoff):
                continue
            registry_observations.append((str(observed or ""), _completeness(row, temporal_row), row))
            if not effective_on(row.get("effective_from"), row.get("effective_to"), assessment):
                continue
            approved_admins.append(row)
        registry_complete = False
        registry_records = []
        for row in tables.get("completeness_record") or []:
            if row.get("scope_key") != "supplementary.approved_external_admins":
                continue
            temporal_row = temporal.get(row.get("source_observation_id") or "")
            observed = observation_time(row, temporal_row)
            if not evidence_eligible(row.get("evidence_availability_at"), observed, cutoff):
                continue
            registry_records.append((str(observed or row.get("evidence_availability_at") or ""), row))
        if registry_records:
            latest_record = sorted(registry_records, key=lambda item: item[0], reverse=True)[0][1]
            registry_complete = latest_record.get("completeness_status") in COMPLETE_STATUSES
        elif registry_observations:
            latest_registry = sorted(registry_observations, key=lambda item: item[0], reverse=True)[0]
            registry_complete = latest_registry[1] in COMPLETE_STATUSES

        freshness_reqs = {}
        for row in tables["freshness_requirement"]:
            temporal_row = temporal.get(row.get("source_observation_id") or "")
            observed = observation_time(row, temporal_row)
            if not evidence_eligible(row.get("evidence_availability_at"), observed, cutoff):
                continue
            if not effective_on(row.get("effective_from") or "2026-04-01", row.get("effective_to"), assessment):
                continue
            freshness_reqs[row["model_id"]] = row
            out["fact_freshness_requirement"].append(
                {
                    **common,
                    "freshness_req_id": gold_key(ctx["assessment_key"], row.get("freshness_requirement_id")),
                    "model_id": row.get("model_id"),
                    "refresh_dependent": row.get("refresh_dependent"),
                    "freshness_class": row.get("freshness_class"),
                    "required_freshness_hours": row.get("required_freshness_hours"),
                    "duration_threshold_minutes": row.get("duration_threshold_minutes"),
                    "evidence_status": "available" if row.get("refresh_dependent") is not None else "insufficient",
                    "source_authority": row.get("source_authority"),
                }
            )

        refresh_by_model: dict[str, list[dict]] = {}
        truncated_models: set[str] = set()
        refresh_completeness: dict[str, tuple[str, str]] = {}
        model_native_ids = {row["model_id"] for row in tables["semantic_model"]}
        for row in tables.get("completeness_record") or []:
            if row.get("scope_kind") != "resource":
                continue
            temporal_row = temporal.get(row.get("source_observation_id") or "")
            observed = observation_time(row, temporal_row)
            if not evidence_eligible(row.get("evidence_availability_at"), observed, cutoff):
                continue
            model_id = row.get("scope_key")
            if not model_id or model_id not in model_native_ids:
                continue
            stamp = str(observed or row.get("evidence_availability_at") or "")
            current = refresh_completeness.get(model_id)
            if current is None or stamp >= current[0]:
                refresh_completeness[model_id] = (stamp, str(row.get("completeness_status") or "unknown"))
        for model_id, (_stamp, status) in refresh_completeness.items():
            if status in {"truncated", "partial", "incomplete"}:
                truncated_models.add(model_id)
        for row in tables["refresh_event"]:
            temporal_row = temporal.get(row.get("source_observation_id") or "")
            observed = row.get("ended_at") or row.get("started_at") or observation_time(row, temporal_row)
            if not evidence_eligible(row.get("evidence_availability_at"), observed, cutoff):
                continue
            ended = parse_timestamp(row.get("ended_at") or row.get("started_at"))
            if ended and ended > as_of:
                continue
            if row.get("completeness_status") in {"truncated", "partial", "incomplete"}:
                truncated_models.add(row["model_id"])
            refresh_by_model.setdefault(row["model_id"], []).append(row)

        bindings_as_of = []
        for row in tables["report_model_binding"]:
            temporal_row = temporal.get(row.get("source_observation_id") or "")
            observed = observation_time(row, temporal_row)
            if not evidence_eligible(row.get("evidence_availability_at"), observed, cutoff):
                continue
            if not effective_on(row.get("effective_start_at") or "2026-04-01", row.get("effective_end_at"), assessment):
                continue
            if observed and parse_date(observed) and parse_date(observed) > assessment:
                continue
            bindings_as_of.append(row)
        latest_binding = {}
        for row in bindings_as_of:
            report_id = report_ids.get(row.get("report_key"))
            stamp = str(observation_time(row, temporal.get(row.get("source_observation_id") or "")) or "")
            current = latest_binding.get(report_id)
            if current is None or stamp >= current[0]:
                latest_binding[report_id] = (stamp, row)

        refresh_states = {}
        for model_id, dim in model_dim.items():
            req = freshness_reqs.get(model_id)
            events = refresh_by_model.get(model_id) or []
            successes = [row for row in events if row.get("refresh_status") == "Completed" and row.get("ended_at")]
            latest_success = max(successes, key=lambda row: str(row.get("ended_at"))) if successes else None
            latest_attempt = max(events, key=lambda row: str(row.get("ended_at") or row.get("started_at") or "")) if events else None
            associated = [
                report_id
                for report_id, pair in latest_binding.items()
                if pair[1].get("model_id") == model_id
            ]
            classification = "unknown_freshness_requirement"
            reason = None
            status = "available"
            hours_since = None
            hours_beyond = None
            dependent = None if not req else req.get("refresh_dependent")
            threshold = None if not req else req.get("required_freshness_hours")
            if req is None or dependent is None:
                classification = "unknown_refresh_dependency" if req is None else "unknown_freshness_requirement"
                status = "insufficient"
                reason = classification
            elif dependent is False:
                classification = "refresh_not_required"
                reason = "not_refresh_dependent"
            elif model_id in truncated_models:
                classification = "truncated_refresh_history"
                status = "insufficient"
                reason = "truncated_refresh_history"
            elif not events:
                classification = "missing_refresh_history"
                status = "insufficient"
                reason = "missing_refresh_history"
            elif latest_success is None:
                classification = "missing_refresh_history"
                status = "insufficient"
                reason = "no_successful_refresh"
            else:
                success_at = parse_timestamp(latest_success.get("ended_at"))
                hours_since = hours_between(as_of, success_at) if success_at else None
                if threshold is None:
                    classification = "unknown_freshness_requirement"
                    status = "insufficient"
                    reason = "unknown_freshness_requirement"
                elif hours_since is not None and hours_since > float(threshold):
                    classification = "confirmed_stale"
                    hours_beyond = hours_since - float(threshold)
                    reason = "stale_success"
                else:
                    classification = "confirmed_fresh"
                    hours_beyond = 0
                    reason = "fresh_success"
            state = {
                **common,
                "refresh_state_id": gold_key(ctx["assessment_key"], model_id, "refresh"),
                "model_id": model_id,
                "workspace_id": dim.get("workspace_id"),
                "refresh_dependent": dependent,
                "required_freshness_hours": threshold,
                "last_successful_refresh_at": None if not latest_success else latest_success.get("ended_at"),
                "latest_refresh_attempt_at": None if not latest_attempt else (latest_attempt.get("ended_at") or latest_attempt.get("started_at")),
                "latest_refresh_status": None if not latest_attempt else latest_attempt.get("refresh_status"),
                "hours_since_success": hours_since,
                "hours_beyond_threshold": hours_beyond,
                "freshness_classification": classification,
                "associated_report_count": len(associated),
                "evidence_status": status,
                "reason_code": reason,
            }
            refresh_states[model_id] = state
            out["fact_model_refresh_state"].append(state)

        # Governance classification and KPIs
        access_by_ws: dict[str, list[dict]] = {}
        for row in access_rows_selected:
            access_by_ws.setdefault(row["workspace_id"], []).append(row)

        contribs = []
        kpi_results = []

        def add_contrib(kpi_id, entity_id, entity_type, role, reason):
            contribs.append(
                {
                    **common,
                    "contribution_id": gold_key(ctx["assessment_key"], kpi_id, entity_id, role, reason),
                    "kpi_id": kpi_id,
                    "entity_id": entity_id,
                    "entity_type": entity_type,
                    "contribution_role": role,
                    "reason_code": reason,
                }
            )

        # KPI 1 unused
        unused = eligible = excluded = unknown = 0
        for row in inactivity_rows:
            if row["usage_classification"] == "eligible_unused":
                unused += 1
                eligible += 1
                add_contrib("unused_content_rate", row["artifact_id"], row["item_type"], "numerator", row["reason_code"])
            elif row["usage_classification"] == "eligible_used":
                eligible += 1
                add_contrib("unused_content_rate", row["artifact_id"], row["item_type"], "denominator", row["reason_code"])
            elif row["usage_classification"] == "new_content":
                excluded += 1
                add_contrib("unused_content_rate", row["artifact_id"], row["item_type"], "excluded", "new_content")
            elif row["usage_classification"] == "outside_scope":
                excluded += 1
                add_contrib("unused_content_rate", row["artifact_id"], row["item_type"], "excluded", row["reason_code"] or "outside_scope")
            else:
                unknown += 1
                add_contrib("unused_content_rate", row["artifact_id"], row["item_type"], "unknown", row["reason_code"] or "insufficient_evidence")
        if not coverage_ok_90:
            kpi_results.append(_kpi(common, "unused_content_rate", "insufficient", None, unused, eligible, eligible, excluded, unknown, 0.0, False, "incomplete_activity_window"))
        elif unknown:
            kpi_results.append(_kpi(common, "unused_content_rate", "insufficient", None, unused, eligible, eligible, excluded, unknown, _ratio(eligible, eligible + unknown) or 0.0, False, "missing_lifecycle_or_unresolved_attribution"))
        elif eligible == 0:
            kpi_results.append(_kpi(common, "unused_content_rate", "not_applicable", None, unused, eligible, eligible, excluded, unknown, 1.0, False, "empty_eligible_population"))
        else:
            kpi_results.append(_kpi(common, "unused_content_rate", "available", _ratio(unused, eligible), unused, eligible, eligible, excluded, unknown, 1.0, True, "unused_definition"))

        # KPI 2 stale
        stale = eligible = excluded = unknown = 0
        for model_id, state in refresh_states.items():
            if state["freshness_classification"] == "refresh_not_required":
                excluded += 1
                add_contrib("stale_content_rate", model_id, "semantic_model", "excluded", "not_refresh_dependent")
            elif state["freshness_classification"] == "confirmed_stale":
                stale += 1
                eligible += 1
                add_contrib("stale_content_rate", model_id, "semantic_model", "numerator", "stale_success")
            elif state["freshness_classification"] == "confirmed_fresh":
                eligible += 1
                add_contrib("stale_content_rate", model_id, "semantic_model", "denominator", "fresh_success")
            else:
                unknown += 1
                add_contrib("stale_content_rate", model_id, "semantic_model", "unknown", state["reason_code"] or "insufficient_refresh")
        if eligible == 0:
            status = "insufficient" if unknown else "not_applicable"
            kpi_results.append(_kpi(common, "stale_content_rate", status, None, stale, eligible, eligible, excluded, unknown, _ratio(eligible, eligible + unknown) or 0.0, False, "refresh_evidence"))
        elif unknown:
            kpi_results.append(_kpi(common, "stale_content_rate", "insufficient", _ratio(stale, eligible), stale, eligible, eligible, excluded, unknown, _ratio(eligible, eligible + unknown) or 0.0, False, "incomplete_refresh_history"))
        else:
            kpi_results.append(_kpi(common, "stale_content_rate", "available", _ratio(stale, eligible), stale, eligible, eligible, excluded, unknown, 1.0, True, "freshness_allowance"))

        # KPI 3 orphaned
        orphaned = eligible = unknown = 0
        for artifact_id, summary in ownership_summary.items():
            if not summary.get("eligible"):
                continue
            if summary["unknown_ownership"]:
                unknown += 1
                add_contrib("orphaned_content_rate", artifact_id, summary["item_type"], "unknown", "missing_or_unresolved_ownership")
            elif summary["confirmed_orphaned"]:
                orphaned += 1
                eligible += 1
                add_contrib("orphaned_content_rate", artifact_id, summary["item_type"], "numerator", "confirmed_orphaned")
            else:
                eligible += 1
                add_contrib("orphaned_content_rate", artifact_id, summary["item_type"], "denominator", "valid_owner")
        if unknown:
            kpi_results.append(_kpi(common, "orphaned_content_rate", "insufficient", _ratio(orphaned, eligible), orphaned, eligible, eligible, 0, unknown, _ratio(eligible, eligible + unknown) or 0.0, False, "ownership_registry"))
        elif eligible == 0:
            kpi_results.append(_kpi(common, "orphaned_content_rate", "not_applicable", None, 0, 0, 0, 0, 0, 1.0, False, "empty_eligible_population"))
        else:
            kpi_results.append(_kpi(common, "orphaned_content_rate", "available", _ratio(orphaned, eligible), orphaned, eligible, eligible, 0, unknown, 1.0, True, "ownership_registry"))

        # Workspace governance
        shared_workspaces = [dim for dim in workspace_dim.values() if dim["workspace_classification"] == "shared"]
        personal_workspaces = [dim for dim in workspace_dim.values() if dim["workspace_classification"] == "personal"]
        unknown_workspaces = [dim for dim in workspace_dim.values() if dim["workspace_classification"] == "unknown"]

        violating = eligible = excluded = unknown = 0
        missing_access_shared = 0
        for dim in shared_workspaces:
            workspace_id = dim["workspace_id"]
            rows = access_by_ws.get(workspace_id) or []
            missing = workspace_id not in access_present
            directs = {
                row["principal_id"]
                for row in rows
                if row.get("principal_type") == "User" and row.get("workspace_role") in {"Member", "Contributor", "Viewer"}
            }
            exception = exception_applies(workspace_id, "direct_user_limit")
            individual_violation = (not exception) and (not missing) and len(directs) > max_direct
            if exception:
                excluded += 1
                add_contrib("individual_access_policy_violation_rate", workspace_id, "workspace", "excluded", "approved_exception")
            elif missing:
                unknown += 1
                missing_access_shared += 1
                add_contrib("individual_access_policy_violation_rate", workspace_id, "workspace", "unknown", "missing_access_extract")
            else:
                eligible += 1
                if individual_violation:
                    violating += 1
                    add_contrib("individual_access_policy_violation_rate", workspace_id, "workspace", "numerator", "direct_user_limit")
                else:
                    add_contrib("individual_access_policy_violation_rate", workspace_id, "workspace", "denominator", "within_direct_user_limit")
            dim["_direct_count"] = len(directs)
            dim["_individual_violation"] = individual_violation
            dim["_access_missing"] = missing
        missing_share = _ratio(missing_access_shared, len(shared_workspaces)) or 0.0
        if missing_share > access_limit:
            kpi_results.append(_kpi(common, "individual_access_policy_violation_rate", "unavailable", None, violating, eligible, eligible, excluded, unknown, _ratio(eligible, eligible + unknown) or 0.0, False, "access_coverage"))
        elif eligible == 0:
            kpi_results.append(_kpi(common, "individual_access_policy_violation_rate", "not_applicable", None, violating, eligible, eligible, excluded, unknown, 1.0, False, "empty_eligible_population"))
        else:
            kpi_results.append(_kpi(common, "individual_access_policy_violation_rate", "available", _ratio(violating, eligible), violating, eligible, eligible, excluded, unknown, _ratio(eligible, eligible + unknown) or 0.0, True, f"max_direct_users={max_direct}"))

        shared_count = eligible = excluded = unknown = 0
        if unknown_workspaces and not personal_workspaces:
            kpi_results.append(_kpi(common, "personal_workspace_sharing_rate", "insufficient", None, 0, 0, 0, 0, len(unknown_workspaces), 0.0, False, "unknown_personal_workspace_population"))
        elif not personal_workspaces:
            kpi_results.append(_kpi(common, "personal_workspace_sharing_rate", "not_applicable", None, 0, 0, 0, 0, 0, 1.0, False, "no_personal_workspaces"))
        else:
            for dim in personal_workspaces:
                workspace_id = dim["workspace_id"]
                if exception_applies(workspace_id, "personal_sharing"):
                    excluded += 1
                    dim["_personal_shared"] = False
                    add_contrib("personal_workspace_sharing_rate", workspace_id, "workspace", "excluded", "approved_sharing_exception")
                    continue
                if workspace_id not in access_present:
                    unknown += 1
                    dim["_personal_shared"] = None
                    add_contrib("personal_workspace_sharing_rate", workspace_id, "workspace", "unknown", "missing_access_extract")
                    continue
                owners = {row["principal_id"] for row in access_by_ws.get(workspace_id, []) if row.get("workspace_role") == "Admin"}
                non_owner_ws = any(
                    row.get("principal_id") not in owners and row.get("workspace_role") in {"Admin", "Member", "Contributor", "Viewer"}
                    for row in access_by_ws.get(workspace_id, [])
                )
                workspace_reports = [report_id for report_id, report in report_dim.items() if report.get("workspace_id") == workspace_id]
                missing_permission = False
                non_owner_item = False
                for report_id in workspace_reports:
                    observed = [row for row in permission_rows if row.get("artifact_id") == report_id]
                    if not observed:
                        missing_permission = True
                    if any(
                        row.get("observation_kind") != "empty"
                        and row.get("principal_id")
                        and row.get("principal_id") not in owners
                        and row.get("access_right") not in {None, "Owner"}
                        for row in observed
                    ):
                        non_owner_item = True
                # Artifact-level sharing uses historically eligible permissions for the
                # personal workspace even when the report is absent from the as-of
                # scanner inventory. Permission evidence is independent of first observation.
                if any(
                    row.get("workspace_id") == workspace_id
                    and row.get("observation_kind") != "empty"
                    and row.get("principal_id")
                    and row.get("principal_id") not in owners
                    and row.get("access_right") not in {None, "Owner"}
                    for row in permission_rows
                ):
                    non_owner_item = True
                if missing_permission:
                    unknown += 1
                    dim["_personal_shared"] = None
                    add_contrib("personal_workspace_sharing_rate", workspace_id, "workspace", "unknown", "missing_item_permission_evidence")
                    continue
                eligible += 1
                shared_flag = non_owner_ws or non_owner_item
                dim["_personal_shared"] = shared_flag
                if shared_flag:
                    shared_count += 1
                    add_contrib("personal_workspace_sharing_rate", workspace_id, "workspace", "numerator", "non_owner_share")
                else:
                    add_contrib("personal_workspace_sharing_rate", workspace_id, "workspace", "denominator", "owner_only")
            if unknown:
                kpi_results.append(_kpi(common, "personal_workspace_sharing_rate", "insufficient", _ratio(shared_count, eligible), shared_count, eligible, eligible, excluded, unknown, _ratio(eligible, eligible + unknown) or 0.0, False, "permission_coverage"))
            else:
                kpi_results.append(_kpi(common, "personal_workspace_sharing_rate", "available", _ratio(shared_count, eligible), shared_count, eligible, eligible, excluded, unknown, 1.0, True, "workspace_and_item_sharing"))

        bad = eligible = excluded = unknown = 0
        for dim in shared_workspaces:
            workspace_id = dim["workspace_id"]
            if exception_applies(workspace_id, "structural_compliance"):
                excluded += 1
                dim["_compliance_reasons"] = "approved_exception"
                add_contrib("non_compliant_workspace_rate", workspace_id, "workspace", "excluded", "structural_exception")
                continue
            if workspace_id not in access_present:
                unknown += 1
                dim["_compliance_reasons"] = "missing_administrator_evidence"
                add_contrib("non_compliant_workspace_rate", workspace_id, "workspace", "unknown", "missing_structure_evidence")
                continue
            admins = [row for row in access_by_ws.get(workspace_id, []) if row.get("workspace_role") == "Admin"]
            valid_admin = False
            for admin in admins:
                principal = principal_dim.get(admin.get("principal_id") or "")
                if admin.get("principal_type") == "User" and principal and principal.get("account_enabled"):
                    valid_admin = True
            tag_present = dim.get("required_tag_present")
            missing_admin = not valid_admin
            missing_tag = tag_present is False
            dim["_missing_admin"] = missing_admin
            dim["_missing_tag"] = missing_tag
            eligible += 1
            if missing_admin or missing_tag:
                bad += 1
                reason = "missing_admin_and_tag" if missing_admin and missing_tag else ("missing_admin" if missing_admin else "missing_tag")
                dim["_compliance_reasons"] = reason
                add_contrib("non_compliant_workspace_rate", workspace_id, "workspace", "numerator", reason)
            else:
                dim["_compliance_reasons"] = "structurally_compliant"
                add_contrib("non_compliant_workspace_rate", workspace_id, "workspace", "denominator", "structurally_compliant")
        if unknown:
            kpi_results.append(_kpi(common, "non_compliant_workspace_rate", "insufficient", _ratio(bad, eligible), bad, eligible, eligible, excluded, unknown, _ratio(eligible, eligible + unknown) or 0.0, False, "structure_coverage"))
        else:
            kpi_results.append(_kpi(common, "non_compliant_workspace_rate", "available", _ratio(bad, eligible), bad, eligible, eligible, excluded, unknown, 1.0, True, "counted_once"))

        approved_pairs = {(row.get("workspace_id"), row.get("principal_id")) for row in approved_admins}
        sprawl = eligible = unknown = 0
        external_facts_written = set()
        for dim in shared_workspaces:
            workspace_id = dim["workspace_id"]
            if workspace_id not in access_present:
                unknown += 1
                dim["_elevated"] = None
                add_contrib("elevated_access_sprawl", workspace_id, "workspace", "unknown", "missing_access_extract")
                continue
            admins = [row for row in access_by_ws.get(workspace_id, []) if row.get("workspace_role") == "Admin"]
            member_admins = []
            unnecessary = 0
            unknown_approval = False
            for admin in admins:
                principal = principal_dim.get(admin.get("principal_id") or "")
                pair = (workspace_id, admin.get("principal_id"))
                guest = bool(principal and principal.get("user_type") == "Guest")
                approved = pair in approved_pairs
                if guest:
                    registry = next((row for row in approved_admins if row.get("workspace_id") == workspace_id and row.get("principal_id") == admin.get("principal_id")), None)
                    if registry and registry.get("approval_status") in {None, ""}:
                        authorization = "confirmed_authorized"
                        approval_status = "registry_presence"
                    elif approved:
                        authorization = "confirmed_authorized"
                        approval_status = registry.get("approval_status") if registry else "approved"
                    elif registry and registry.get("approval_status") not in {"approved", None, ""}:
                        authorization = "unknown_authorization"
                        unknown_approval = True
                        approval_status = registry.get("approval_status")
                    elif not registry_complete:
                        authorization = "unknown_authorization"
                        unknown_approval = True
                        approval_status = None
                    else:
                        authorization = "confirmed_unauthorized"
                        approval_status = None
                    fact_id = gold_key(ctx["assessment_key"], workspace_id, admin.get("principal_id"), "external_admin")
                    if fact_id not in external_facts_written:
                        out["fact_approved_external_admin"].append(
                            {
                                **common,
                                "admin_fact_id": fact_id,
                                "principal_id": admin.get("principal_id"),
                                "workspace_id": workspace_id,
                                "guest_or_external": True,
                                "governed_production_workspace": dim.get("required_tag_present") is True,
                                "historical_admin_assignment": True,
                                "approval_status": approval_status,
                                "authorization_classification": authorization,
                                "effective_from": None if not registry else date_text(registry.get("effective_from")),
                                "effective_to": None if not registry else date_text(registry.get("effective_to")),
                                "evidence_status": "available" if authorization != "unknown_authorization" else "incomplete",
                                "source_authority": "supplementary.approved_external_admins",
                            }
                        )
                        external_facts_written.add(fact_id)
                    if authorization == "confirmed_unauthorized":
                        unnecessary += 1
                        add_contrib("elevated_access_sprawl", f"{workspace_id}:{admin.get('principal_id')}", "principal", "diagnostic", "unapproved_guest_admin")
                    elif authorization == "unknown_authorization":
                        unknown_approval = True
                elif principal and principal.get("user_type") == "Member":
                    if pair not in approved_pairs:
                        member_admins.append(admin)
            if len(member_admins) > 1:
                unnecessary += len(member_admins) - 1
            if unknown_approval and unnecessary == 0:
                unknown += 1
                dim["_elevated"] = None
                add_contrib("elevated_access_sprawl", workspace_id, "workspace", "unknown", "unknown_administrator_approval")
                continue
            eligible += 1
            dim["_elevated"] = bool(unnecessary)
            dim["_unknown_approval"] = unknown_approval
            if unnecessary:
                sprawl += 1
                add_contrib("elevated_access_sprawl", workspace_id, "workspace", "numerator", "unnecessary_admin")
            else:
                add_contrib("elevated_access_sprawl", workspace_id, "workspace", "denominator", "approved_admins_only")
        missing_share = _ratio(unknown, eligible + unknown) or 0.0
        if unknown and missing_share > access_limit:
            kpi_results.append(_kpi(common, "elevated_access_sprawl", "unavailable", None, sprawl, eligible, eligible, 0, unknown, _ratio(eligible, eligible + unknown) or 0.0, False, "access_coverage"))
        else:
            kpi_results.append(_kpi(common, "elevated_access_sprawl", "available" if unknown == 0 else "insufficient", _ratio(sprawl, eligible), sprawl, eligible, eligible, 0, unknown, _ratio(eligible, eligible + unknown) or 0.0, unknown == 0, "approved_external_admins_excluded"))

        for row in approved_admins:
            fact_id = gold_key(ctx["assessment_key"], row.get("workspace_id"), row.get("principal_id"), "external_admin")
            if fact_id in external_facts_written:
                continue
            principal = principal_dim.get(row.get("principal_id") or "")
            workspace = workspace_dim.get(row.get("workspace_id") or "")
            assigned = any(
                item.get("workspace_id") == row.get("workspace_id")
                and item.get("principal_id") == row.get("principal_id")
                and item.get("workspace_role") == "Admin"
                for item in access_rows_selected
            )
            out["fact_approved_external_admin"].append(
                {
                    **common,
                    "admin_fact_id": fact_id,
                    "principal_id": row.get("principal_id"),
                    "workspace_id": row.get("workspace_id"),
                    "guest_or_external": bool(principal and principal.get("user_type") == "Guest"),
                    "governed_production_workspace": bool(workspace and workspace.get("required_tag_present")),
                    "historical_admin_assignment": assigned,
                    "approval_status": row.get("approval_status") or "registry_presence",
                    "authorization_classification": "confirmed_authorized" if assigned else "outside_applicable_scope",
                    "effective_from": date_text(row.get("effective_from")),
                    "effective_to": date_text(row.get("effective_to")),
                    "evidence_status": "available",
                    "source_authority": row.get("source_authority"),
                }
            )

        for dim in list(shared_workspaces) + list(personal_workspaces):
            workspace_id = dim["workspace_id"]
            out["fact_workspace_governance_classification"].append(
                {
                    **common,
                    "governance_class_id": gold_key(ctx["assessment_key"], workspace_id, "governance"),
                    "workspace_id": workspace_id,
                    "workspace_classification": dim.get("workspace_classification"),
                    "direct_non_admin_user_count": dim.get("_direct_count"),
                    "individual_access_violation": dim.get("_individual_violation"),
                    "personal_workspace_shared": dim.get("_personal_shared"),
                    "missing_enabled_admin": dim.get("_missing_admin"),
                    "missing_required_tag": dim.get("_missing_tag"),
                    "compliance_reasons": dim.get("_compliance_reasons"),
                    "elevated_access_violation": dim.get("_elevated"),
                    "unknown_approval_status": dim.get("_unknown_approval"),
                    "access_evidence_status": "unavailable" if dim.get("_access_missing") else "available",
                    "permission_evidence_status": "available",
                    "tag_evidence_status": "available" if dim.get("workspace_tags") is not None or dim.get("required_tag_present") is False else "available",
                    "evidence_status": "available",
                }
            )

        for result in kpi_results:
            out["fact_assessment_kpi"].append(result)
            out["fact_evidence_sufficiency"].append(
                {
                    **common,
                    "sufficiency_id": gold_key(ctx["assessment_key"], result["kpi_id"], "sufficiency"),
                    "result_kind": "kpi",
                    "result_id": result["assessment_kpi_id"],
                    "numerator_evidence": result["evidence_status"],
                    "denominator_evidence": result["evidence_status"],
                    "population_eligibility": "assessed",
                    "source_completeness": result["evidence_status"],
                    "temporal_coverage": result["evidence_coverage"],
                    "unresolved_attribution": any(row.get("unresolved_attribution_exposure") for row in inactivity_rows),
                    "missing_classifications": result["unknown_population"],
                    "applicable_exceptions": result["excluded_population"],
                    "evidence_status": result["evidence_status"],
                    "reason_codes": result["reason_codes"],
                }
            )
        out["fact_kpi_contribution"].extend(contribs)

        # Views
        buckets: dict[tuple, int] = {}
        for row in inactivity_rows:
            key = (row.get("inactivity_bucket") or "unbucketed", row.get("inactivity_evidence_classification"))
            buckets[key] = buckets.get(key, 0) + 1
        for (bucket, classification), count in sorted(buckets.items()):
            out["vw_content_inactivity_distribution"].append(
                {**common, "inactivity_bucket": bucket, "inactivity_evidence_classification": classification, "item_count": count}
            )
        for row in inactivity_rows:
            out["vw_unused_content_investigation"].append(
                {
                    **common,
                    "artifact_id": row["artifact_id"],
                    "item_type": row["item_type"],
                    "workspace_id": row["workspace_id"],
                    "content_age_days": row["content_age_days"],
                    "last_qualifying_consumption_at": row["last_qualifying_consumption_at"],
                    "inactivity_days": row["inactivity_days"],
                    "inactivity_lower_bound_days": row.get("inactivity_lower_bound_days"),
                    "inactivity_evidence_classification": row.get("inactivity_evidence_classification"),
                    "coverage_complete_90d": row.get("coverage_complete_90d"),
                    "coverage_complete_after_consumption": row.get("coverage_complete_after_consumption"),
                    "usage_classification": row["usage_classification"],
                    "unused_kpi_eligible": row["unused_kpi_eligible"],
                    "unused_90d_flag": row["unused_90d_flag"],
                    "reason_code": row["reason_code"],
                    "evidence_status": row["evidence_status"],
                }
            )
        for artifact_id, summary in ownership_summary.items():
            out["vw_orphaned_content"].append(
                {
                    **common,
                    "artifact_id": artifact_id,
                    "item_type": summary["item_type"],
                    "workspace_id": summary["workspace_id"],
                    "ownership_classification": summary["ownership_classification"],
                    "confirmed_orphaned": summary["confirmed_orphaned"],
                    "unknown_ownership": summary["unknown_ownership"],
                    "no_active_employee_owner": summary["no_active_employee_owner"],
                    "approved_non_person_owner": summary["approved_non_person_owner"],
                    "owner_count": summary["owner_count"],
                    "evidence_status": summary["evidence_status"],
                }
            )
        for row in out["fact_workspace_access_state"]:
            if row["assessment_key"] != ctx["assessment_key"]:
                continue
            out["vw_workspace_access"].append(
                {
                    **common,
                    "workspace_id": row["workspace_id"],
                    "principal_id": row["principal_id"],
                    "principal_type": row["principal_type"],
                    "workspace_role": row["workspace_role"],
                    "direct_assignment": row["direct_assignment"],
                    "assignment_completeness": row["assignment_completeness"],
                    "evidence_status": row["evidence_status"],
                    "last_known_state": row.get("last_known_state"),
                    "assessment_confirmed_state": row.get("assessment_confirmed_state"),
                    "assessment_eligibility": row.get("assessment_eligibility"),
                    "selection_reason": row.get("selection_reason"),
                }
            )
        for row in exception_facts:
            out["vw_governance_exceptions"].append(
                {
                    **common,
                    "exception_id": row["exception_id"],
                    "exception_type": row["exception_type"],
                    "policy_id": row["policy_id"],
                    "workspace_id": row["workspace_id"],
                    "approval_status": row["approval_status"],
                    "applicable": row["applicable"],
                    "applicability_reason": row["applicability_reason"],
                    "effective_from": row["effective_from"],
                    "effective_to": row["effective_to"],
                }
            )
        for model_id, state in refresh_states.items():
            model = model_dim.get(model_id) or {}
            associated = [
                (report_id, pair[1])
                for report_id, pair in latest_binding.items()
                if pair[1].get("model_id") == model_id
            ]
            if not associated:
                out["vw_stale_models_and_reports"].append(
                    {
                        **common,
                        "model_id": model_id,
                        "model_name": model.get("model_name"),
                        "model_workspace_id": model.get("workspace_id"),
                        "report_id": None,
                        "report_name": None,
                        "report_workspace_id": None,
                        "last_successful_refresh_at": state.get("last_successful_refresh_at"),
                        "hours_beyond_threshold": state.get("hours_beyond_threshold"),
                        "freshness_classification": state.get("freshness_classification"),
                        "cross_workspace_binding": None,
                        "has_associated_report": False,
                        "evidence_status": state.get("evidence_status"),
                    }
                )
            for report_id, binding in associated:
                report = report_dim.get(report_id) or {}
                out["vw_stale_models_and_reports"].append(
                    {
                        **common,
                        "model_id": model_id,
                        "model_name": model.get("model_name"),
                        "model_workspace_id": binding.get("model_workspace_id") or model.get("workspace_id"),
                        "report_id": report_id,
                        "report_name": report.get("report_name"),
                        "report_workspace_id": binding.get("report_workspace_id") or report.get("workspace_id"),
                        "last_successful_refresh_at": state.get("last_successful_refresh_at"),
                        "hours_beyond_threshold": state.get("hours_beyond_threshold"),
                        "freshness_classification": state.get("freshness_classification"),
                        "cross_workspace_binding": binding.get("is_cross_workspace"),
                        "has_associated_report": True,
                        "evidence_status": state.get("evidence_status"),
                    }
                )

    return out


def _kpi(common, kpi_id, status, actual, numerator, denominator, eligible, excluded, unknown, coverage, official, reason):
    return {
        **common,
        "assessment_kpi_id": gold_key(common["assessment_key"], kpi_id),
        "kpi_id": kpi_id,
        "numerator": numerator,
        "denominator": denominator,
        "actual_value": actual,
        "unit": "ratio",
        "evidence_status": status,
        "official_eligible": official,
        "candidate_disposition": "parallel_gold_v2_migration_candidate",
        "reason_codes": reason,
        "eligible_population": eligible,
        "excluded_population": excluded,
        "unknown_population": unknown,
        "evidence_coverage": coverage,
    }
