"""Versioned historical consumption attribution."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from platform_intelligence.silver_v2.identity import observation_key
from platform_intelligence.silver_v2.taxonomy import classify_operation

ATTRIBUTION_RULE_VERSION = "silver-attribution-de07a1-1"


@lru_cache(maxsize=4)
def load_policy(project_root: str) -> dict:
    path = Path(project_root) / "config" / "contracts" / "silver" / "attribution-policy.json"
    return json.loads(path.read_text(encoding="utf-8"))


def verified_event_model_operations(project_root: Path) -> set[str]:
    policy = load_policy(str(project_root))
    return set((policy.get("verified_event_model_operations") or {}).keys())


def add_attribution(
    builder,
    event: dict,
    target: str | None,
    kind: str,
    binding_observation_id: str | None,
    env: dict,
    *,
    method: str,
    resolution_status: str,
    unresolved_reason: str | None = None,
    conflict_status: str | None = None,
    counts_as_consumption: bool = False,
) -> None:
    classified = classify_operation(builder.context.project_root, event.get("operation_name"))
    attribution_id = observation_key("attribution", event["activity_event_id"], target or "", kind)
    builder.add(
        "activity_attribution",
        {
            "attribution_id": attribution_id,
            "activity_event_id": event["activity_event_id"],
            "target_artifact_id": target,
            "attribution_kind": kind,
            "binding_observation_id": binding_observation_id,
            "attribution_method": method,
            "attribution_rule_version": ATTRIBUTION_RULE_VERSION,
            "taxonomy_version": classified["taxonomy_version"],
            "resolution_status": resolution_status,
            "unresolved_reason": unresolved_reason,
            "conflict_status": conflict_status,
            "native_model_id": event.get("model_id"),
            "source_operation": event.get("operation_name"),
            "counts_as_consumption": counts_as_consumption,
            **env,
        },
        (attribution_id,),
    )


def attribute_activity(builder, historical_binding, as_text) -> None:
    reports = {row["report_id"]: row for row in builder.tables["report"]}
    models = {row["model_id"]: row for row in builder.tables["semantic_model"]}
    artifacts = {row["artifact_id"]: row for row in builder.tables["artifact"]}
    bindings_by_report: dict[str, list[dict]] = {}
    report_keys = {row["report_key"]: row["report_id"] for row in builder.tables["report"]}
    for binding in builder.tables["report_model_binding"]:
        report_id = report_keys.get(binding.get("report_key"))
        if report_id:
            bindings_by_report.setdefault(report_id, []).append(binding)
    verified = verified_event_model_operations(builder.context.project_root)
    for event in builder.tables["activity_event"]:
        classified = classify_operation(builder.context.project_root, event.get("operation_name"))
        env = {
            key: event[key]
            for key in (
                "tenant_id",
                "source_observation_id",
                "evidence_availability_at",
                "acquired_at",
                "completeness_status",
                "lineage_id",
                "transformation_run_id",
            )
        }
        report_id = event.get("report_id")
        model_id = event.get("model_id")
        event_at = as_text(event.get("event_at"))
        consumption = classified["activity_category"] == "consumption"
        item_attribution = classified["item_attribution"]
        if report_id:
            resolved = report_id in reports or report_id in artifacts
            add_attribution(
                builder,
                event,
                report_id,
                "direct_report" if resolved else "unresolved_report",
                None,
                env,
                method="direct_report",
                resolution_status="resolved" if resolved else "unresolved",
                unresolved_reason=None if resolved else "unresolved_canonical_report",
                counts_as_consumption=consumption and resolved,
            )
        native_model_event = consumption and (
            item_attribution == "model_only" or (item_attribution == "contextual_report_or_model" and not report_id)
        )
        if native_model_event:
            if not model_id:
                add_attribution(
                    builder,
                    event,
                    None,
                    "missing_native_identifier",
                    None,
                    env,
                    method="unresolved",
                    resolution_status="unresolved",
                    unresolved_reason="missing_event_model_identifier",
                )
            else:
                resolved = model_id in models or model_id in artifacts
                add_attribution(
                    builder,
                    event,
                    model_id,
                    "direct_model" if resolved else "unresolved_model",
                    None,
                    env,
                    method="native_model_operation",
                    resolution_status="resolved" if resolved else "unresolved",
                    unresolved_reason=None if resolved else "unresolved_canonical_model",
                    counts_as_consumption=resolved,
                )
            continue
        needs_model = consumption and item_attribution in {"report_and_bound_model", "contextual_report_or_model"} and report_id
        if needs_model:
            binding, binding_status = historical_binding(builder, bindings_by_report.get(report_id) or [], event_at)
            verified_event = event.get("operation_name") in verified
            model_resolved = bool(model_id) and (model_id in models or model_id in artifacts)
            if verified_event and model_id and model_resolved:
                conflict_status = None
                if binding_status == "conflicting_historical_binding":
                    conflict_status = "structural_conflict_preserved"
                elif binding and binding.get("model_id") and binding.get("model_id") != model_id:
                    conflict_status = "structural_disagreement"
                    add_attribution(
                        builder,
                        event,
                        binding.get("model_id"),
                        "competing_structural_binding",
                        binding.get("source_observation_id"),
                        env,
                        method="historical_binding_candidate",
                        resolution_status="conflicting",
                        conflict_status="structural_disagreement",
                        counts_as_consumption=False,
                    )
                add_attribution(
                    builder,
                    event,
                    model_id,
                    "event_level_model",
                    None if not binding else binding.get("source_observation_id"),
                    env,
                    method="event_level_model",
                    resolution_status="resolved",
                    conflict_status=conflict_status,
                    counts_as_consumption=True,
                )
            elif verified_event and model_id and not model_resolved:
                add_attribution(
                    builder,
                    event,
                    model_id,
                    "unresolved_model",
                    None,
                    env,
                    method="unresolved",
                    resolution_status="unresolved",
                    unresolved_reason="unresolved_canonical_model",
                )
            elif binding and binding.get("model_id"):
                add_attribution(
                    builder,
                    event,
                    binding.get("model_id"),
                    "indirect_model",
                    binding.get("source_observation_id"),
                    env,
                    method="historical_binding",
                    resolution_status="resolved",
                    unresolved_reason="unverified_event_model_semantics" if model_id and not verified_event else None,
                    counts_as_consumption=True,
                )
            else:
                reason = binding_status
                if model_id and not verified_event:
                    reason = "unverified_event_model_semantics" if binding_status == "missing_historical_binding" else binding_status
                elif not model_id and binding_status == "missing_historical_binding":
                    reason = "missing_historical_binding"
                add_attribution(
                    builder,
                    event,
                    None,
                    binding_status,
                    None,
                    env,
                    method="unresolved",
                    resolution_status="conflicting" if binding_status == "conflicting_historical_binding" else "unresolved",
                    unresolved_reason=reason,
                    conflict_status="structural_conflict" if binding_status == "conflicting_historical_binding" else None,
                )
        if not report_id and not model_id:
            add_attribution(
                builder,
                event,
                None,
                "missing_native_identifier",
                None,
                env,
                method="unresolved",
                resolution_status="unresolved",
                unresolved_reason="missing_native_identifier",
            )
