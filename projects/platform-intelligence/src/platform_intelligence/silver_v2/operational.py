"""DE-06E operational intelligence construction from persisted Bronze evidence."""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from urllib.parse import parse_qs, urlparse

from platform_intelligence.silver_v2.extract import records, scanner_result, values
from platform_intelligence.silver_v2.history import completeness_of, envelope
from platform_intelligence.silver_v2.identity import entity_key, observation_key
from platform_intelligence.silver_v2.identity_resolution import source_observation_time
from platform_intelligence.silver_v2.quality import issue
from platform_intelligence.silver_v2.attribution import attribute_activity
from platform_intelligence.silver_v2.taxonomy import classify_operation, taxonomy_rows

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

OPERATIONAL_SOURCES = {
    "powerbi.activity_events",
    "powerbi.refresh_history",
    "powerbi.refreshables",
    "powerbi.gateways",
    "graph.user_license_assignments",
    "graph.subscribed_skus",
    "graph.license_details",
    "fabric.tenant_settings",
    "telemetry.capacity_overview_events",
    "supplementary.adoption_targets",
    "supplementary.approved_external_admins",
    "supplementary.capacity_expenditure",
    "supplementary.capacity_performance",
    "supplementary.content_lifecycle",
    "supplementary.employment_status",
    "supplementary.freshness_requirements",
    "supplementary.gateway_architecture",
    "supplementary.gateway_availability",
    "supplementary.gateway_inventory",
    "supplementary.governance_exceptions",
    "supplementary.governance_policy",
    "supplementary.incidents",
    "supplementary.license_expenditure",
    "supplementary.ownership_registry",
    "supplementary.workload_requirements",
}

REFRESH_STATUS = {
    "Completed": "completed",
    "Failed": "failed",
    "Disabled": "cancelled",
    "Cancelled": "cancelled",
    "Unknown": "unknown",
    "InProgress": "in_progress",
}

GATEWAY_STATE = {
    "available": "available",
    "unavailable": "unavailable",
    "maintenance": "planned_maintenance",
    "planned_maintenance": "planned_maintenance",
    "unknown": "unknown",
    "unobserved": "unobserved",
}

DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")
USER_RE = re.compile(r"/users/([0-9a-fA-F-]{36})")
DATASET_RE = re.compile(r"/datasets/([0-9a-fA-F-]{36})")


def _after_cutoff(builder, value) -> bool:
    cutoff = getattr(builder.context, "cutoff", None)
    stamp = _utc(value) or _as_text(value)
    if not cutoff or not stamp:
        return False
    return stamp >= str(cutoff).replace("+00:00", "Z")


def apply_operational(builder) -> None:
    _taxonomy(builder)
    _missing_source_completeness(builder)
    activity_seen: dict[str, dict] = {}
    coverage: dict[str, dict] = {}
    failed_days: set[str] = set()
    refresh_seen: dict[tuple[str, str], dict] = {}
    incident_seen: dict[str, dict] = {}
    ordered = sorted(builder.selected, key=lambda item: 0 if item["observation"].get("source_id") == "graph.subscribed_skus" else 1)
    for item in ordered:
        observation = item["observation"]
        payload = item["payload"]
        source_id = observation.get("source_id")
        if source_id == "powerbi.activity_events":
            _activity(builder, observation, payload, activity_seen, coverage, failed_days)
        elif source_id == "powerbi.refresh_history":
            _refresh(builder, observation, payload, refresh_seen)
        elif source_id == "powerbi.refreshables":
            _refreshables(builder, observation, payload)
        elif source_id in {"powerbi.gateways", "supplementary.gateway_inventory"}:
            _gateways(builder, observation, payload, source_id)
        elif source_id == "supplementary.gateway_availability":
            _gateway_intervals(builder, observation, payload)
        elif source_id == "supplementary.gateway_architecture":
            _gateway_architecture(builder, observation, payload)
        elif source_id in {"supplementary.capacity_performance", "telemetry.capacity_overview_events"}:
            _capacity(builder, observation, payload, source_id)
        elif source_id == "graph.user_license_assignments":
            _licenses(builder, observation, payload)
        elif source_id == "graph.subscribed_skus":
            _skus(builder, observation, payload)
        elif source_id == "graph.license_details":
            _legacy_license_details(builder, observation, payload)
        elif source_id == "fabric.tenant_settings":
            _tenant_settings(builder, observation, payload)
        elif source_id == "supplementary.ownership_registry":
            _ownership(builder, observation, payload)
        elif source_id == "supplementary.employment_status":
            _employment(builder, observation, payload)
        elif source_id == "supplementary.content_lifecycle":
            _lifecycle(builder, observation, payload)
        elif source_id == "supplementary.freshness_requirements":
            _freshness(builder, observation, payload)
        elif source_id == "supplementary.governance_policy":
            _policy(builder, observation, payload)
        elif source_id == "supplementary.governance_exceptions":
            _exceptions(builder, observation, payload)
        elif source_id == "supplementary.approved_external_admins":
            _admins(builder, observation, payload)
        elif source_id == "supplementary.adoption_targets":
            _adoption(builder, observation, payload)
        elif source_id == "supplementary.workload_requirements":
            _workload(builder, observation, payload)
        elif source_id == "supplementary.incidents":
            _incidents(builder, observation, payload, incident_seen)
        elif source_id == "supplementary.license_expenditure":
            _license_cost(builder, observation, payload)
        elif source_id == "supplementary.capacity_expenditure":
            _capacity_cost(builder, observation, payload)
        elif source_id == "powerbi.workspace_scanner":
            _scanner_gateways(builder, observation, payload)
    _write_coverage(builder, coverage, failed_days)
    _attribute_activity(builder)


def _env(builder, observation: dict) -> tuple[str, dict]:
    lineage_id = builder.lineage_for(observation)
    return lineage_id, envelope(observation, builder.context.run_id, lineage_id)


def _taxonomy(builder) -> None:
    for row in taxonomy_rows(builder.context.project_root):
        rule_id = observation_key("taxonomy", row["taxonomy_version"], row["operation_name"])
        builder.add("activity_taxonomy", {"taxonomy_rule_id": rule_id, **row}, (rule_id,))


def _missing_source_completeness(builder) -> None:
    present = {item["observation"].get("source_id") for item in builder.selected}
    dummy = builder.selected[0]["observation"] if builder.selected else None
    if dummy is None:
        return
    for source_id, status in (
        ("supplementary.employment_status", "missing"),
        ("supplementary.gateway_inventory", "missing"),
        ("powerbi.gateways", "unsupported"),
        ("graph.license_details", "unsupported"),
        ("telemetry.capacity_overview_events", "unavailable"),
    ):
        if source_id not in present:
            builder.completeness(dummy, "source", source_id, status)


def _activity(builder, observation: dict, payload: object, seen: dict[str, dict], coverage: dict[str, dict], failed_days: set[str]) -> None:
    status = completeness_of(observation)
    days = _activity_days(observation, payload)
    resource_id = observation.get("resource_id") or ""
    if DATE_RE.fullmatch(str(resource_id)):
        days = sorted(set(days) | {resource_id})
    window_status = status
    events = []
    if isinstance(payload, dict):
        events = [item for item in payload.get("activityEventEntities") or [] if isinstance(item, dict)]
        if payload.get("continuationToken"):
            window_status = "partial" if status == "complete" else status
    if status in {"unauthorized", "failed", "pending"}:
        window_status = status
    elif status == "complete" and not events and not (isinstance(payload, dict) and payload.get("continuationToken")):
        window_status = "complete_empty"
    for day in days or [_day(((observation.get("timing") or {}).get("source_observation_time")))]:
        if not day:
            continue
        if window_status in {"failed", "unauthorized", "missing", "pending"}:
            failed_days.add(day)
        previous = coverage.get(day)
        coverage[day] = _merge_coverage(previous, observation, window_status)
    if status not in {"complete", "partial"} or not isinstance(payload, dict):
        builder.completeness(observation, "extraction_window", observation["observation_id"], window_status)
        return
    builder.completeness(observation, "extraction_window", observation["observation_id"], window_status)
    lineage_id, env = _env(builder, observation)
    for event in events:
        source_event_id = event.get("Id")
        if not source_event_id:
            _quarantine(builder, observation, "powerbi.activity_events", "missing-event-id", "missing_native_event_identifier")
            continue
        operation = event.get("Operation") or event.get("Activity")
        event_at = _utc(event.get("CreationTime"))
        row = {
            "activity_event_id": observation_key("activity_event", builder.context.tenant_id, source_event_id),
            "source_event_id": source_event_id,
            "operation_name": operation,
            "event_at": event_at,
            "actor_principal_id": event.get("UserId"),
            "workspace_id": event.get("WorkspaceId"),
            "report_id": event.get("ReportId"),
            "model_id": event.get("DatasetId"),
            **env,
        }
        previous = seen.get(source_event_id)
        if previous is None:
            seen[source_event_id] = row
            builder.add("activity_event", row, (row["activity_event_id"],))
            classified = classify_operation(builder.context.project_root, operation)
            classification_id = observation_key("classification", row["activity_event_id"], classified["taxonomy_version"])
            builder.add(
                "activity_classification",
                {
                    "classification_id": classification_id,
                    "activity_event_id": row["activity_event_id"],
                    "taxonomy_version": classified["taxonomy_version"],
                    "activity_category": classified["activity_category"],
                    "classification_status": classified["classification_status"],
                    **env,
                },
                (classification_id,),
            )
        else:
            builder.completeness(observation, "event", source_event_id, "duplicate_extraction")
            if (previous.get("operation_name"), previous.get("event_at"), previous.get("report_id")) != (operation, event_at, event.get("ReportId")):
                quality = issue(
                    builder.context.run_id,
                    "activity_event",
                    "duplicate_event_conflict",
                    "warning",
                    f"Repeated source event {source_event_id} has conflicting attributes",
                    builder.context.tenant_id,
                    observation["observation_id"],
                    env["evidence_availability_at"],
                    lineage_id,
                )
                builder.add("data_quality_issue", quality, (quality["issue_id"],))


def _attribute_activity(builder) -> None:
    attribute_activity(builder, _historical_binding, _as_text)


def _binding_covers_event(builder, binding: dict, event_at: str | None) -> bool:
    if not event_at:
        return True
    start = _as_text(binding.get("effective_start_at"))
    end = _as_text(binding.get("effective_end_at"))
    if start:
        if start > event_at:
            return False
        if end and end <= event_at:
            return False
        return True
    observation = builder.observation_by_id.get(binding.get("source_observation_id"))
    observed = source_observation_time(observation)
    if not observed or observed > event_at:
        return False
    return True


def _historical_binding(builder, bindings: list[dict], event_at: str | None) -> tuple[dict | None, str]:
    eligible = [binding for binding in bindings if _binding_covers_event(builder, binding, event_at)]
    if not eligible:
        return None, "missing_historical_binding"
    dated = [row for row in eligible if row.get("effective_start_at")]
    pool = dated or eligible
    if dated:
        pool.sort(key=lambda row: (_as_text(row.get("effective_start_at")) or "", _as_text(row.get("evidence_availability_at")) or "", row.get("source_observation_id") or ""))
        latest_time = _as_text(pool[-1].get("effective_start_at"))
        latest = [row for row in pool if _as_text(row.get("effective_start_at")) == latest_time]
    else:
        pool.sort(key=lambda row: (_as_text(row.get("evidence_availability_at")) or "", row.get("source_observation_id") or ""))
        latest_time = _as_text(pool[-1].get("evidence_availability_at"))
        latest = [row for row in pool if _as_text(row.get("evidence_availability_at")) == latest_time]
    models = {row.get("model_id") for row in latest if row.get("model_id")}
    if len(models) > 1:
        return None, "conflicting_historical_binding"
    chosen = next((row for row in reversed(latest) if row.get("resolution_status") == "resolved" and row.get("model_id")), latest[-1])
    if not chosen.get("model_id"):
        return None, "missing_historical_binding"
    return chosen, "resolved"


def _refresh(builder, observation: dict, payload: object, seen: dict[tuple[str, str], dict]) -> None:
    status = completeness_of(observation)
    model_id = observation.get("resource_id") or _dataset_id(observation)
    if status in {"unauthorized", "failed", "pending"}:
        builder.completeness(observation, "resource", model_id or observation["observation_id"], status)
        return
    rows = values(payload) if payload is not None else []
    truncated = isinstance(payload, dict) and bool(payload.get("@odata.nextLink") or payload.get("continuationToken"))
    if status == "complete" and not rows:
        builder.completeness(observation, "resource", model_id or observation["observation_id"], "complete_empty")
    elif truncated:
        builder.completeness(observation, "resource", model_id or observation["observation_id"], "truncated")
    else:
        builder.completeness(observation, "resource", model_id or observation["observation_id"], status)
    if payload is None:
        return
    lineage_id, env = _env(builder, observation)
    for item in rows:
        request_id = item.get("requestId")
        native_model = item.get("datasetId") or model_id
        if not request_id or not native_model:
            _quarantine(builder, observation, "powerbi.refresh_history", str(request_id or native_model or "missing"), "missing_refresh_identity")
            continue
        started = _utc(item.get("startTime"))
        ended = _utc(item.get("endTime"))
        native_status = item.get("status")
        if started and ended and ended < started:
            quality = issue(
                builder.context.run_id,
                "refresh_event",
                "invalid_refresh_interval",
                "warning",
                f"Refresh {request_id} has end before start",
                builder.context.tenant_id,
                observation["observation_id"],
                env["evidence_availability_at"],
                lineage_id,
            )
            builder.add("data_quality_issue", quality, (quality["issue_id"],))
        row = {
            "refresh_event_id": observation_key("refresh_event", native_model, request_id),
            "model_id": native_model,
            "request_id": request_id,
            "refresh_status": native_status,
            "refresh_type": item.get("refreshType"),
            "started_at": started,
            "ended_at": ended,
            **env,
        }
        key = (native_model, request_id)
        previous = seen.get(key)
        if previous is None or _newer_source_observation(builder, observation, previous):
            if previous is not None:
                builder.tables["refresh_event"] = [item for item in builder.tables["refresh_event"] if item["refresh_event_id"] != previous["refresh_event_id"]]
                builder.seen["refresh_event"].discard((previous["refresh_event_id"],))
            seen[key] = {**row, "source_observation_id": observation["observation_id"]}
            builder.add("refresh_event", row, (row["refresh_event_id"],))
        else:
            builder.completeness(observation, "event", request_id, "duplicate_extraction")


def _refreshables(builder, observation: dict, payload: object) -> None:
    status = completeness_of(observation)
    builder.completeness(observation, "source", "powerbi.refreshables", status)
    if status not in {"complete", "partial"} or payload is None:
        return
    _, env = _env(builder, observation)
    for item in values(payload):
        model_id = item.get("id")
        observation_id = observation_key("refreshable", model_id or "", observation["observation_id"])
        builder.add(
            "refreshable_observation",
            {
                "refreshable_observation_id": observation_id,
                "model_id": model_id,
                "refresh_kind": item.get("kind"),
                **env,
            },
            (observation_id,),
        )


def _gateways(builder, observation: dict, payload: object, source_id: str) -> None:
    status = completeness_of(observation)
    builder.completeness(observation, "source", source_id, status)
    if status not in {"complete", "partial"} or payload is None:
        return
    rows = records(payload) if source_id.startswith("supplementary.") else values(payload)
    if source_id.startswith("supplementary.") and isinstance(payload, dict) and payload.get("classification") == "simulated_api":
        _quarantine(builder, observation, source_id, source_id, "supplementary_relabelled_as_api")
    _, env = _env(builder, observation)
    for item in rows:
        gateway_id = item.get("id") or item.get("gateway_id")
        if not gateway_id:
            continue
        gateway_key = _ensure_gateway(builder, gateway_id)
        observation_id = observation_key("gateway_observation", gateway_key, observation["observation_id"])
        builder.add(
            "gateway_observation",
            {
                "gateway_observation_id": observation_id,
                "gateway_key": gateway_key,
                "gateway_name": item.get("name") or item.get("gateway_name"),
                "gateway_status": item.get("gatewayStatus") or item.get("gateway_status") or item.get("state"),
                **env,
            },
            (observation_id,),
        )


def _gateway_intervals(builder, observation: dict, payload: object) -> None:
    status = completeness_of(observation)
    builder.completeness(observation, "source", "supplementary.gateway_availability", status)
    if status not in {"complete", "partial"} or payload is None:
        return
    _, env = _env(builder, observation)
    seen = {}
    for item in records(payload):
        gateway_id = item.get("gateway_id")
        start = _utc(item.get("interval_start") or item.get("interval_start_at"))
        if _after_cutoff(builder, start):
            continue
        native = (item.get("state") or item.get("availability_state") or "unknown")
        state = GATEWAY_STATE.get(str(native).lower(), "unknown")
        if gateway_id:
            _ensure_gateway(builder, gateway_id)
        interval_id = observation_key("gateway_interval", gateway_id or "", start or "", observation["observation_id"])
        key = (gateway_id, start)
        previous = seen.get(key)
        if previous and previous != state:
            quality = issue(
                builder.context.run_id,
                "gateway_availability_interval",
                "conflicting_gateway_state",
                "warning",
                f"Conflicting gateway states for {gateway_id} at {start}",
                builder.context.tenant_id,
                observation["observation_id"],
                env["evidence_availability_at"],
                env["lineage_id"],
            )
            builder.add("data_quality_issue", quality, (quality["issue_id"],))
        seen[key] = state
        builder.add(
            "gateway_availability_interval",
            {
                "gateway_interval_id": interval_id,
                "gateway_id": gateway_id,
                "interval_start_at": start,
                "availability_state": state,
                "interval_end_at": _utc(item.get("interval_end") or item.get("interval_end_at")),
                **env,
            },
            (interval_id,),
        )
        if item.get("interval_end"):
            builder.completeness(observation, "interval", f"{gateway_id}|{start}|{item.get('interval_end')}", "complete")


def _gateway_architecture(builder, observation: dict, payload: object) -> None:
    if completeness_of(observation) not in {"complete", "partial"} or payload is None:
        return
    _, env = _env(builder, observation)
    for item in records(payload):
        assignment_id = observation_key("gateway_architecture", item.get("model_id") or "", item.get("architecture_class") or "", observation["observation_id"])
        builder.add(
            "gateway_architecture_assignment",
            {
                "architecture_assignment_id": assignment_id,
                "model_id": item.get("model_id"),
                "architecture_class": item.get("architecture_class"),
                "source_authority": "supplementary.gateway_architecture",
                **env,
            },
            (assignment_id,),
        )


def _scanner_gateways(builder, observation: dict, payload: object) -> None:
    result = scanner_result(payload)
    if result is None:
        return
    for workspace in result.get("workspaces") or []:
        for dataset in workspace.get("datasets") or []:
            gateway_id = dataset.get("gatewayId")
            model_id = dataset.get("id")
            if gateway_id:
                _ensure_gateway(builder, gateway_id)
                builder.completeness(observation, "gateway_dependency", f"{model_id}|{gateway_id}", "resolved")
            elif "gatewayId" in dataset:
                builder.completeness(observation, "gateway_dependency", f"{model_id}|", "unresolved")


def _capacity(builder, observation: dict, payload: object, source_id: str) -> None:
    status = completeness_of(observation)
    builder.completeness(observation, "source", source_id, status)
    if status not in {"complete", "partial"} or payload is None:
        return
    lineage_id, env = _env(builder, observation)
    rows = records(payload) if source_id.startswith("supplementary.") else values(payload)
    for item in rows:
        capacity_id = item.get("capacity_id") or item.get("capacityId")
        start = _utc(item.get("hour_start") or item.get("interval_start") or item.get("timestamp"))
        if _after_cutoff(builder, start):
            continue
        observed = item.get("telemetry_observed")
        eligible = item.get("eligible_operations")
        delayed = item.get("delayed_operations")
        rejected = item.get("rejected_operations")
        normal = item.get("normal_operations")
        interactive = item.get("interactive_operations")
        background = item.get("background_operations")
        provisioned_minutes = item.get("provisioned_minutes")
        observed_minutes = item.get("observed_minutes")
        utilization = item.get("utilization_pct")
        if observed is False:
            builder.completeness(observation, "interval", f"{capacity_id}|{start}", "missing")
            eligible = delayed = rejected = normal = interactive = background = observed_minutes = utilization = None
        elif None not in {normal, delayed, rejected, eligible}:
            if int(normal) + int(delayed) + int(rejected) != int(eligible) or int(delayed) < 0 or int(rejected) < 0:
                _quarantine(builder, observation, source_id, f"{capacity_id}|{start}", "operation_counts_do_not_reconcile")
                continue
        duration_seconds = None if provisioned_minutes is None else int(provisioned_minutes) * 60
        interval_end = _utc(item.get("interval_end") or item.get("interval_end_at")) or _add_seconds(start, duration_seconds)
        utilization_id = observation_key("capacity_utilization", capacity_id or "", start or "", observation["observation_id"])
        row_env = dict(env)
        if observed is False:
            row_env["completeness_status"] = "missing"
        builder.add(
            "capacity_utilization_observation",
            {
                "capacity_utilization_id": utilization_id,
                "capacity_id": capacity_id,
                "interval_start_at": start,
                "interval_end_at": interval_end,
                "observation_duration_seconds": duration_seconds,
                "provisioned_minutes": None if provisioned_minutes is None else int(provisioned_minutes),
                "observed_minutes": None if observed_minutes is None else int(observed_minutes),
                "utilization_pct": None if utilization is None else float(utilization),
                "utilization_unit": None if utilization is None else "percent",
                "interactive_operations": None if interactive is None else int(interactive),
                "background_operations": None if background is None else int(background),
                "normal_operations": None if normal is None else int(normal),
                "telemetry_observed": observed,
                "sku_name": item.get("sku_name") or item.get("sku"),
                "provisioned_capacity_units": item.get("provisioned_capacity_units"),
                "consumed_capacity_unit_seconds": item.get("consumed_capacity_unit_seconds"),
                "provisioned_capacity_unit_seconds": item.get("provisioned_capacity_unit_seconds"),
                "measurement_origin": source_id,
                "throttling_classification": _throttling_classification(observed, delayed, rejected),
                "eligible_operations": None if eligible is None else int(eligible),
                "delayed_operations": None if delayed is None else int(delayed),
                "rejected_operations": None if rejected is None else int(rejected),
                **row_env,
            },
            (utilization_id,),
        )
        if capacity_id:
            builder.ensure_capacity(capacity_id)


def _licenses(builder, observation: dict, payload: object) -> None:
    status = completeness_of(observation)
    builder.completeness(observation, "source", "graph.user_license_assignments", status)
    if status not in {"complete", "partial"} or payload is None:
        return
    _, env = _env(builder, observation)
    sku_parts = {row.get("sku_id"): row.get("sku_part_number") for row in builder.tables["license_sku"]}
    for user in values(payload):
        principal_id = user.get("id")
        states = user.get("licenseAssignmentStates") or []
        assigned = {item.get("skuId"): item for item in user.get("assignedLicenses") or [] if isinstance(item, dict)}
        if not states and not assigned:
            builder.completeness(observation, "principal", principal_id or "", "complete_empty")
            continue
        if not states:
            for sku_id, item in assigned.items():
                _license_row(builder, observation, env, principal_id, sku_id, sku_parts.get(sku_id), "unknown", "assigned_licenses", item)
                _principal_plans(builder, observation, env, principal_id, sku_id, item, "assigned_licenses")
            continue
        for state in states:
            sku_id = state.get("skuId")
            origin = "group" if state.get("assignedByGroup") else "direct"
            assignment_state = state.get("state") or "unknown"
            if state.get("error") and str(state.get("error")) not in {"None", "none", ""}:
                assignment_state = f"error:{state.get('error')}"
            _license_row(builder, observation, env, principal_id, sku_id, sku_parts.get(sku_id), assignment_state, origin, state)
            assigned_item = assigned.get(sku_id) or {}
            _principal_plans(builder, observation, env, principal_id, sku_id, assigned_item, origin)


def _license_row(builder, observation, env, principal_id, sku_id, sku_part, state, origin, raw) -> None:
    assignment_id = observation_key("license_assignment", principal_id or "", sku_id or "", origin, observation["observation_id"], str((raw or {}).get("assignedByGroup") or ""))
    builder.add(
        "user_license_assignment",
        {
            "license_assignment_id": assignment_id,
            "principal_id": principal_id,
            "sku_id": sku_id,
            "sku_part_number": sku_part,
            "assignment_state": state,
            "assignment_source": origin,
            "assigned_by_group_id": (raw or {}).get("assignedByGroup"),
            **env,
        },
        (assignment_id,),
    )


def _skus(builder, observation: dict, payload: object) -> None:
    if completeness_of(observation) not in {"complete", "partial"} or payload is None:
        return
    _, env = _env(builder, observation)
    for item in values(payload):
        sku_id = item.get("skuId") or item.get("id")
        observation_id = observation_key("license_sku", sku_id or "", observation["observation_id"])
        prepaid = item.get("prepaidUnits") if isinstance(item.get("prepaidUnits"), dict) else {}
        builder.add(
            "license_sku",
            {
                "sku_observation_id": observation_id,
                "sku_id": sku_id,
                "sku_part_number": item.get("skuPartNumber"),
                "capability_status": item.get("capabilityStatus"),
                "consumed_units": item.get("consumedUnits"),
                "enabled_units": prepaid.get("enabled"),
            },
            (observation_id,),
        )
        plans = item.get("servicePlans")
        if not isinstance(plans, list):
            builder.completeness(observation, "sku_service_plans", sku_id or "", "unknown")
            continue
        if not plans:
            builder.completeness(observation, "sku_service_plans", sku_id or "", "complete_empty")
        for plan in plans:
            if not isinstance(plan, dict):
                continue
            plan_id = plan.get("servicePlanId") or plan.get("id")
            plan_observation_id = observation_key("license_service_plan", sku_id or "", plan_id or "", observation["observation_id"])
            builder.add(
                "license_service_plan",
                {
                    "service_plan_observation_id": plan_observation_id,
                    "sku_id": sku_id,
                    "service_plan_id": plan_id,
                    "service_plan_name": plan.get("servicePlanName") or plan.get("name"),
                    "provisioning_status": plan.get("provisioningStatus"),
                    "applies_to": plan.get("appliesTo"),
                    **env,
                },
                (plan_observation_id,),
            )


def _legacy_license_details(builder, observation: dict, payload: object) -> None:
    origin = ((observation.get("provenance") or {}).get("origin") or "")
    status = completeness_of(observation)
    if status == "unsupported" or origin not in {"historical_replay", "simulated_api", "simulator", "supplementary", "legacy_import"}:
        builder.completeness(observation, "source", "graph.license_details", "unsupported")
        return
    if status not in {"complete", "partial"} or payload is None:
        builder.completeness(observation, "source", "graph.license_details", status)
        return
    _, env = _env(builder, observation)
    principal_id = observation.get("resource_id") or _license_user_id(observation)
    builder.completeness(observation, "source", "graph.license_details", "complete")
    builder.completeness(observation, "acquisition", "graph.license_details.unattended", "unsupported")
    rows = values(payload)
    if not rows:
        builder.completeness(observation, "principal", principal_id or "", "complete_empty")
        return
    for item in rows:
        sku_id = item.get("skuId")
        sku_part = item.get("skuPartNumber")
        _license_row(builder, observation, env, principal_id, sku_id, sku_part, "unknown", "legacy_license_details", item)
        _principal_plans(builder, observation, env, principal_id, sku_id, item, "legacy_license_details")


def _principal_plans(builder, observation, env, principal_id, sku_id, raw, origin) -> None:
    sku_plans = [row for row in builder.tables["license_service_plan"] if row.get("sku_id") == sku_id]
    disabled = None
    if isinstance(raw, dict) and "disabledPlans" in raw:
        disabled = {str(item) for item in (raw.get("disabledPlans") or [])}
    if disabled is None:
        if not sku_plans:
            plan_id = observation_key("principal_plan", principal_id or "", sku_id or "", "unknown", observation["observation_id"], origin)
            builder.add(
                "principal_service_plan_observation",
                {
                    "principal_service_plan_id": plan_id,
                    "principal_id": principal_id,
                    "sku_id": sku_id,
                    "service_plan_id": None,
                    "service_plan_name": None,
                    "plan_state": "unknown",
                    "assignment_source": origin,
                    **env,
                },
                (plan_id,),
            )
            return
        for plan in sku_plans:
            plan_id = observation_key("principal_plan", principal_id or "", sku_id or "", plan.get("service_plan_id") or "", observation["observation_id"], origin)
            builder.add(
                "principal_service_plan_observation",
                {
                    "principal_service_plan_id": plan_id,
                    "principal_id": principal_id,
                    "sku_id": sku_id,
                    "service_plan_id": plan.get("service_plan_id"),
                    "service_plan_name": plan.get("service_plan_name"),
                    "plan_state": "unknown",
                    "assignment_source": origin,
                    **env,
                },
                (plan_id,),
            )
        return
    known = {plan.get("service_plan_id"): plan for plan in sku_plans}
    for plan_id_value in sorted(disabled):
        plan = known.get(plan_id_value) or {}
        row_id = observation_key("principal_plan", principal_id or "", sku_id or "", plan_id_value, observation["observation_id"], origin)
        builder.add(
            "principal_service_plan_observation",
            {
                "principal_service_plan_id": row_id,
                "principal_id": principal_id,
                "sku_id": sku_id,
                "service_plan_id": plan_id_value,
                "service_plan_name": plan.get("service_plan_name"),
                "plan_state": "disabled",
                "assignment_source": origin,
                **env,
            },
            (row_id,),
        )
    if not sku_plans:
        row_id = observation_key("principal_plan", principal_id or "", sku_id or "", "unknown", observation["observation_id"], origin)
        builder.add(
            "principal_service_plan_observation",
            {
                "principal_service_plan_id": row_id,
                "principal_id": principal_id,
                "sku_id": sku_id,
                "service_plan_id": None,
                "service_plan_name": None,
                "plan_state": "unknown",
                "assignment_source": origin,
                **env,
            },
            (row_id,),
        )
        return
    for plan in sku_plans:
        if plan.get("service_plan_id") in disabled:
            continue
        row_id = observation_key("principal_plan", principal_id or "", sku_id or "", plan.get("service_plan_id") or "", observation["observation_id"], origin)
        builder.add(
            "principal_service_plan_observation",
            {
                "principal_service_plan_id": row_id,
                "principal_id": principal_id,
                "sku_id": sku_id,
                "service_plan_id": plan.get("service_plan_id"),
                "service_plan_name": plan.get("service_plan_name"),
                "plan_state": "enabled",
                "assignment_source": origin,
                **env,
            },
            (row_id,),
        )


def _tenant_settings(builder, observation: dict, payload: object) -> None:
    status = completeness_of(observation)
    source_availability = "acquired" if status in {"complete", "partial"} else status
    _, env = _env(builder, observation)
    settings = []
    if isinstance(payload, dict):
        settings = payload.get("tenantSettings") or payload.get("value") or []
    if status not in {"complete", "partial"}:
        builder.add(
            "tenant_setting_observation",
            {
                "tenant_setting_observation_id": observation_key("tenant_setting", observation["observation_id"], "unavailable"),
                "setting_name": None,
                "setting_value": None,
                "source_availability": source_availability,
                **env,
            },
            (observation_key("tenant_setting", observation["observation_id"], "unavailable"),),
        )
        return
    for item in settings:
        if not isinstance(item, dict):
            continue
        name = item.get("settingName") or item.get("name")
        observation_id = observation_key("tenant_setting", observation["observation_id"], name or "")
        value = item.get("enabled")
        builder.add(
            "tenant_setting_observation",
            {
                "tenant_setting_observation_id": observation_id,
                "setting_name": name,
                "setting_value": None if value is None else str(value).lower(),
                "source_availability": source_availability,
                **env,
            },
            (observation_id,),
        )


def _ownership(builder, observation: dict, payload: object) -> None:
    if completeness_of(observation) not in {"complete", "partial"} or payload is None:
        builder.completeness(observation, "source", "supplementary.ownership_registry", completeness_of(observation))
        return
    _, env = _env(builder, observation)
    rows = records(payload)
    if not rows:
        builder.completeness(observation, "source", "supplementary.ownership_registry", "complete_empty")
    for item in rows:
        assignment_id = observation_key("ownership", item.get("item_id") or "", item.get("owner_principal_id") or "", observation["observation_id"])
        owner_kind = item.get("owner_kind") or item.get("ownership_role")
        builder.add(
            "ownership_assignment",
            {
                "ownership_assignment_id": assignment_id,
                "artifact_id": item.get("item_id") or item.get("artifact_id"),
                "owner_principal_id": item.get("owner_principal_id"),
                "ownership_role": owner_kind or "owner",
                "item_type": item.get("item_type") or item.get("artifact_type"),
                "owner_kind": owner_kind,
                "owner_status": item.get("owner_status"),
                "effective_from": _date(item.get("effective_from")),
                "effective_to": _date(item.get("effective_to")),
                "approval_status": item.get("approval_status"),
                "source_authority": "supplementary.ownership_registry",
                **env,
            },
            (assignment_id,),
        )


def _employment(builder, observation: dict, payload: object) -> None:
    status = completeness_of(observation)
    source_availability = "acquired" if status in {"complete", "partial"} else status
    _, env = _env(builder, observation)
    if status not in {"complete", "partial"} or payload is None:
        builder.completeness(observation, "source", "supplementary.employment_status", status)
        return
    for item in records(payload):
        principal_id = item.get("principal_id") or item.get("user_id")
        principal_key = None
        if principal_id:
            principal_key, _ = builder.resolve_principal(principal_id)
            if principal_key is None:
                principal_key = builder.ensure_principal(principal_id, "User")
        observation_id = observation_key("employment", principal_id or "", observation["observation_id"])
        builder.add(
            "employment_status_observation",
            {
                "employment_observation_id": observation_id,
                "principal_key": principal_key,
                "employment_status": item.get("employment_status") or item.get("status"),
                "source_availability": source_availability,
                **env,
            },
            (observation_id,),
        )


def _lifecycle(builder, observation: dict, payload: object) -> None:
    if completeness_of(observation) not in {"complete", "partial"} or payload is None:
        return
    _, env = _env(builder, observation)
    for item in records(payload):
        observation_id = observation_key("lifecycle", item.get("content_id") or item.get("artifact_id") or "", observation["observation_id"])
        builder.add(
            "content_lifecycle_observation",
            {
                "lifecycle_observation_id": observation_id,
                "artifact_id": item.get("content_id") or item.get("artifact_id"),
                "lifecycle_state": item.get("lifecycle_status") or item.get("lifecycle_state"),
                "artifact_type": item.get("content_type") or item.get("artifact_type"),
                "workspace_id": item.get("workspace_id"),
                "created_at": _utc(item.get("created_at")),
                "deleted_at": _utc(item.get("deleted_at")),
                "effective_from": _date(item.get("effective_from")),
                "effective_to": _date(item.get("effective_to")),
                "source_observed_at": _utc(item.get("observed_at")),
                "source_classification": item.get("source_classification"),
                "source_authority": "supplementary.content_lifecycle",
                **env,
            },
            (observation_id,),
        )


def _freshness(builder, observation: dict, payload: object) -> None:
    if completeness_of(observation) not in {"complete", "partial"} or payload is None:
        return
    _, env = _env(builder, observation)
    for item in records(payload):
        requirement_id = observation_key("freshness", item.get("model_id") or "", observation["observation_id"])
        hours = item.get("max_age_hours") if item.get("max_age_hours") is not None else item.get("required_freshness_hours")
        duration = item.get("duration_threshold_minutes")
        dependent = item.get("refresh_dependent")
        builder.add(
            "freshness_requirement",
            {
                "freshness_requirement_id": requirement_id,
                "model_id": item.get("model_id"),
                "required_freshness_hours": None if hours is None else int(hours),
                "refresh_dependent": None if dependent is None else bool(dependent),
                "freshness_class": item.get("freshness_class"),
                "duration_threshold_minutes": None if duration is None else int(duration),
                "duration_threshold_unit": None if duration is None else (item.get("duration_threshold_unit") or "minutes"),
                "effective_from": _date(item.get("effective_from")),
                "effective_to": _date(item.get("effective_to")),
                "exception_reference": item.get("exception_reference") or item.get("approved_exception_reference"),
                "source_authority": "supplementary.freshness_requirements",
                **env,
            },
            (requirement_id,),
        )


def _policy(builder, observation: dict, payload: object) -> None:
    if completeness_of(observation) not in {"complete", "partial"} or payload is None:
        return
    document = payload.get("document") if isinstance(payload, dict) else None
    if not isinstance(document, dict):
        return
    policy_id = document.get("policy_id") or document.get("version") or "policy"
    _, env = _env(builder, observation)
    builder.add(
        "governance_policy",
        {
            "policy_id": policy_id,
            "policy_version": document.get("version") or document.get("policy_version"),
            "policy_document": json.dumps(document, sort_keys=True),
            **env,
        },
        (policy_id,),
    )


def _exceptions(builder, observation: dict, payload: object) -> None:
    if completeness_of(observation) not in {"complete", "partial"} or payload is None:
        return
    _, env = _env(builder, observation)
    for item in records(payload):
        exception_id = item.get("exception_id") or observation_key("exception", observation["observation_id"], item.get("reason") or "")
        builder.add(
            "governance_exception",
            {
                "exception_id": exception_id,
                "exception_scope": item.get("workspace_id") or item.get("exception_scope"),
                "exception_reason": item.get("reason") or item.get("exception_reason"),
                "exception_type": item.get("exception_type"),
                "policy_id": item.get("policy_id"),
                "workspace_id": item.get("workspace_id"),
                "principal_id": item.get("principal_id"),
                "artifact_id": item.get("artifact_id") or item.get("item_id"),
                "approval_status": item.get("approval_status"),
                "approval_reference": item.get("approval_reference"),
                "effective_from": _date(item.get("effective_from")),
                "effective_to": _date(item.get("effective_to")),
                "source_observed_at": _utc(item.get("observed_at")),
                "source_authority": "supplementary.governance_exceptions",
                **env,
            },
            (exception_id,),
        )


def _admins(builder, observation: dict, payload: object) -> None:
    if completeness_of(observation) not in {"complete", "partial"} or payload is None:
        return
    _, env = _env(builder, observation)
    for item in records(payload):
        admin_id = observation_key("approved_admin", item.get("principal_id") or "", item.get("workspace_id") or "", observation["observation_id"])
        builder.add(
            "approved_external_admin",
            {
                "approved_admin_id": admin_id,
                "principal_id": item.get("principal_id"),
                "workspace_id": item.get("workspace_id"),
                "role_scope": item.get("role_scope") or item.get("role"),
                "effective_from": _date(item.get("effective_from")),
                "effective_to": _date(item.get("effective_to")),
                "approval_status": item.get("approval_status"),
                "source_authority": "supplementary.approved_external_admins",
                **env,
            },
            (admin_id,),
        )


def _adoption(builder, observation: dict, payload: object) -> None:
    if completeness_of(observation) not in {"complete", "partial"} or payload is None:
        return
    _, env = _env(builder, observation)
    document = payload.get("document") if isinstance(payload, dict) else None
    rows = records(payload)
    if isinstance(document, dict):
        for key, value in document.items():
            if key == "version":
                continue
            if isinstance(value, list):
                for item in value:
                    if not isinstance(item, dict):
                        continue
                    scope = item.get("period_start") or item.get("target_scope") or key
                    numeric = item.get("full_month_active_users")
                    if numeric is None:
                        numeric = item.get("target_value")
                    target_id = observation_key("adoption_target", str(scope), observation["observation_id"])
                    builder.add(
                        "adoption_target",
                        {
                            "adoption_target_id": target_id,
                            "target_scope": str(scope),
                            "target_value": None if numeric is None else float(numeric),
                            "period_start": _date(item.get("period_start")),
                            "period_end": _date(item.get("period_end")),
                            "source_authority": "supplementary.adoption_targets",
                            **env,
                        },
                        (target_id,),
                    )
                continue
            if isinstance(value, dict):
                continue
            target_id = observation_key("adoption_target", key, observation["observation_id"])
            builder.add(
                "adoption_target",
                {
                    "adoption_target_id": target_id,
                    "target_scope": key,
                    "target_value": None if value is None else float(value),
                    "period_start": None,
                    "period_end": None,
                    "source_authority": "supplementary.adoption_targets",
                    **env,
                },
                (target_id,),
            )
    for item in rows:
        target_id = observation_key("adoption_target", item.get("target_scope") or "", observation["observation_id"])
        builder.add(
            "adoption_target",
            {
                "adoption_target_id": target_id,
                "target_scope": item.get("target_scope"),
                "target_value": item.get("target_value"),
                "period_start": _date(item.get("period_start")),
                "period_end": _date(item.get("period_end")),
                "source_authority": "supplementary.adoption_targets",
                **env,
            },
            (target_id,),
        )


def _workload(builder, observation: dict, payload: object) -> None:
    if completeness_of(observation) not in {"complete", "partial"} or payload is None:
        return
    _, env = _env(builder, observation)
    for item in records(payload):
        requirement_id = observation_key("workload", item.get("workspace_id") or item.get("workload_id") or "", observation["observation_id"])
        license_requirement = item.get("license_requirement") or item.get("required_sku")
        builder.add(
            "workload_requirement",
            {
                "workload_requirement_id": requirement_id,
                "workload_id": item.get("workload_id") or item.get("workspace_id"),
                "required_sku": license_requirement,
                "workspace_id": item.get("workspace_id"),
                "license_requirement": license_requirement,
                "capacity_placement": item.get("capacity_placement"),
                "effective_from": _date(item.get("effective_from")),
                "effective_to": _date(item.get("effective_to")),
                "source_authority": "supplementary.workload_requirements",
                **env,
            },
            (requirement_id,),
        )


def _incidents(builder, observation: dict, payload: object, seen: dict[str, dict]) -> None:
    if completeness_of(observation) not in {"complete", "partial"} or payload is None:
        builder.completeness(observation, "source", "supplementary.incidents", completeness_of(observation))
        return
    _, env = _env(builder, observation)
    for item in records(payload):
        incident_id = item.get("incident_id")
        if _after_cutoff(builder, item.get("opened_time") or item.get("opened_at")):
            continue
        if not incident_id:
            _quarantine(builder, observation, "supplementary.incidents", "missing-incident-id", "missing_incident_identifier")
            continue
        row = {
            "incident_id": incident_id,
            "severity": None if item.get("severity") is None else int(item.get("severity")),
            "category": item.get("category"),
            "opened_at": _utc(item.get("opened_time") or item.get("opened_at")),
            **env,
        }
        previous = seen.get(incident_id)
        native_status = item.get("status")
        normalized_status = _normalize_incident_status(native_status)
        previous_status = None if previous is None else previous.get("normalized_status")
        reopened = bool(previous_status in {"resolved", "closed"} and normalized_status in {"open", "active", "reopened"})
        if item.get("reopened") is True:
            reopened = True
        observation_id = observation_key("incident_observation", incident_id, observation["observation_id"], native_status or "", str(item.get("severity") or ""), item.get("resolved_time") or item.get("resolved_at") or "")
        builder.add(
            "incident_observation",
            {
                "incident_observation_id": observation_id,
                "incident_id": incident_id,
                "native_status": native_status,
                "normalized_status": normalized_status,
                "severity": None if item.get("severity") is None else int(item.get("severity")),
                "normalized_severity": _normalize_incident_severity(item.get("severity")),
                "opened_at": _utc(item.get("opened_time") or item.get("opened_at")),
                "resolved_at": _utc(item.get("resolved_time") or item.get("resolved_at")),
                "reopened": reopened,
                "category": item.get("category"),
                "affected_resource_id": item.get("affected_resource_id") or item.get("resource_id"),
                "impact": item.get("impact"),
                "effective_at": _utc(item.get("effective_at") or item.get("resolved_time") or item.get("opened_time") or item.get("opened_at")),
                "duplicate_of": item.get("duplicate_of"),
                **env,
            },
            (observation_id,),
        )
        if previous is None or _newer_source_observation(builder, observation, previous):
            if previous is not None:
                builder.tables["incident"] = [existing for existing in builder.tables["incident"] if existing["incident_id"] != incident_id]
                builder.seen["incident"].discard((incident_id,))
            seen[incident_id] = {**row, "normalized_status": normalized_status, "source_observation_id": observation["observation_id"]}
            builder.add("incident", row, (incident_id,))
        builder.completeness(observation, "incident", incident_id, completeness_of(observation))


def _license_cost(builder, observation: dict, payload: object) -> None:
    if completeness_of(observation) not in {"complete", "partial"} or payload is None:
        builder.completeness(observation, "source", "supplementary.license_expenditure", completeness_of(observation) if payload is None else "missing")
        return
    _, env = _env(builder, observation)
    rows = records(payload)
    if not rows:
        builder.completeness(observation, "source", "supplementary.license_expenditure", "complete_empty")
    for item in rows:
        if _after_cutoff(builder, item.get("period_start")):
            continue
        expenditure_id = observation_key("license_expenditure", item.get("period_start") or "", item.get("period_end") or "", item.get("sku_part_number") or "", str(item.get("amount") if item.get("amount") is not None else item.get("amount_demonstration_dollars") or ""), observation["observation_id"])
        builder.add(
            "license_expenditure",
            {
                "license_expenditure_id": expenditure_id,
                "period_start": _date(item.get("period_start")),
                "sku_part_number": item.get("sku_part_number"),
                "amount": _amount(item),
                "currency_code": item.get("currency_code") or item.get("currency") or ("USD" if "amount_demonstration_dollars" in item else None),
                "period_end": _date(item.get("period_end")),
                "expenditure_category": item.get("expenditure_category") or "license",
                "source_authority": "supplementary.license_expenditure",
                **env,
            },
            (expenditure_id,),
        )


def _capacity_cost(builder, observation: dict, payload: object) -> None:
    if completeness_of(observation) not in {"complete", "partial"} or payload is None:
        builder.completeness(observation, "source", "supplementary.capacity_expenditure", completeness_of(observation) if payload is None else "missing")
        return
    _, env = _env(builder, observation)
    for item in records(payload):
        if _after_cutoff(builder, item.get("period_start")):
            continue
        expenditure_id = observation_key("capacity_expenditure", item.get("capacity_id") or "", item.get("period_start") or "", item.get("period_end") or "", str(item.get("amount") if item.get("amount") is not None else item.get("amount_demonstration_dollars") or ""), observation["observation_id"])
        builder.add(
            "capacity_expenditure",
            {
                "capacity_expenditure_id": expenditure_id,
                "period_start": _date(item.get("period_start")),
                "capacity_id": item.get("capacity_id"),
                "amount": _amount(item),
                "currency_code": item.get("currency_code") or item.get("currency") or ("USD" if "amount_demonstration_dollars" in item else None),
                "period_end": _date(item.get("period_end")),
                "expenditure_category": item.get("expenditure_category") or "capacity",
                "source_authority": "supplementary.capacity_expenditure",
                **env,
            },
            (expenditure_id,),
        )


def _write_coverage(builder, coverage: dict[str, dict], failed_days: set[str]) -> None:
    for day, item in sorted(coverage.items()):
        observation = item["observation"]
        _, env = _env(builder, observation)
        coverage_id = observation_key("activity_coverage", builder.context.tenant_id, day)
        recovered = day in failed_days and item["status"] in {"complete", "complete_empty"}
        status = "recovered" if recovered else item["status"]
        builder.add(
            "activity_coverage_period",
            {
                "coverage_period_id": coverage_id,
                "activity_date": _date(day),
                "coverage_status": status,
                "available_at": env["evidence_availability_at"],
                **env,
            },
            (coverage_id,),
        )


def _merge_coverage(previous: dict | None, observation: dict, status: str) -> dict:
    rank = {
        "complete": 6,
        "complete_empty": 6,
        "recovered": 6,
        "partial": 4,
        "truncated": 3,
        "unauthorized": 2,
        "failed": 1,
        "pending": 1,
        "missing": 0,
    }
    if previous is None or rank.get(status, 0) >= rank.get(previous["status"], 0):
        return {"observation": observation, "status": status}
    return previous


def _ensure_gateway(builder, gateway_id: str) -> str:
    key = entity_key(builder.context.tenant_id, "gateway", gateway_id)
    builder.add("gateway", {"gateway_key": key, "tenant_id": builder.context.tenant_id, "gateway_id": gateway_id}, (key,))
    return key


def _quarantine(builder, observation: dict, source_id: str, record_key: str, reason: str) -> None:
    _, env = _env(builder, observation)
    quarantine_id = observation_key("quarantine", source_id, record_key, reason, observation["observation_id"])
    builder.add(
        "quarantine_record",
        {"quarantine_id": quarantine_id, "source_id": source_id, "record_key": record_key, "quarantine_reason": reason, **env},
        (quarantine_id,),
    )


def _activity_days(observation: dict, payload: object) -> list[str]:
    days = set()
    request = observation.get("request") or {}
    destination = request.get("destination") or request.get("url") or ""
    for match in DATE_RE.findall(str(destination)):
        days.add(match)
    parsed = urlparse(str(destination))
    query = parse_qs(parsed.query)
    for key in ("startDateTime", "endDateTime"):
        for value in query.get(key) or []:
            days.add(value.strip("'")[:10])
    if isinstance(payload, dict):
        for event in payload.get("activityEventEntities") or []:
            if isinstance(event, dict) and event.get("CreationTime"):
                days.add(str(event.get("CreationTime"))[:10])
    return sorted(day for day in days if day)


def _request_url(observation: dict) -> str:
    request = observation.get("request") or {}
    return str(request.get("sanitized_url") or request.get("destination") or "")


def _dataset_id(observation: dict) -> str | None:
    match = DATASET_RE.search(_request_url(observation))
    return match.group(1) if match else None


def _license_user_id(observation: dict) -> str | None:
    match = USER_RE.search(_request_url(observation))
    return match.group(1) if match else None


def _add_seconds(start: str | None, seconds: int | None) -> str | None:
    if not start or seconds is None:
        return None
    parsed = datetime.fromisoformat(start.replace("Z", "+00:00"))
    return (parsed + timedelta(seconds=int(seconds))).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _throttling_classification(observed, delayed, rejected) -> str:
    if observed is False:
        return "missing_telemetry"
    if delayed is None and rejected is None:
        return "unknown"
    delayed_n = 0 if delayed is None else int(delayed)
    rejected_n = 0 if rejected is None else int(rejected)
    if delayed_n > 0 or rejected_n > 0:
        return "throttled"
    return "none_observed"


def _normalize_incident_status(value) -> str:
    if value is None or str(value).strip() == "":
        return "unknown"
    text = str(value).strip().lower()
    if text in {"open", "active", "new"}:
        return "open"
    if text in {"resolved", "closed", "complete"}:
        return "resolved"
    if text in {"reopened", "reopen"}:
        return "reopened"
    return "unknown"


def _normalize_incident_severity(value) -> str | None:
    if value is None or value == "":
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        return "unknown"
    if number <= 1:
        return "critical"
    if number == 2:
        return "high"
    if number == 3:
        return "medium"
    return "low"


def _utc(value) -> str | None:
    if not value:
        return None
    text = str(value).replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _date(value) -> date | None:
    if not value:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    text = str(value)[:10]
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def _day(value) -> str | None:
    if not value:
        return None
    return str(value)[:10]


def _newer_source_observation(builder, observation: dict, previous: dict) -> bool:
    current = source_observation_time(observation)
    prior_observation = builder.observation_by_id.get(previous.get("source_observation_id"))
    prior = source_observation_time(prior_observation)
    if current and prior:
        return current >= prior
    if current and not prior:
        return True
    return False


def _as_text(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return str(value)


def _amount(item: dict) -> Decimal | None:
    raw = item.get("amount")
    if raw is None:
        raw = item.get("amount_demonstration_dollars")
    if raw is None:
        return None
    return Decimal(str(raw)).quantize(Decimal("0.01"))
