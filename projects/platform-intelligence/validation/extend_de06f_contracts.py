"""Extend approved Silver contracts for DE-06F architectural directions."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "config" / "contracts" / "silver"

OBS = [
    ("tenant_id", "string", "utf8", False, "Fictional or enterprise tenant identifier."),
    ("source_observation_id", "string", "utf8", False, "Bronze observation identifier."),
    ("evidence_availability_at", "timestamp_utc", "timestamp[us, UTC]", False, "When the evidence became available."),
    ("acquired_at", "timestamp_utc", "timestamp[us, UTC]", True, "Acquisition completion time when recorded."),
    ("completeness_status", "string", "utf8", False, "Observation completeness."),
    ("lineage_id", "string", "utf8", False, "Evidence lineage identifier."),
    ("transformation_run_id", "string", "utf8", False, "Silver transformation run identifier."),
]


def C(name, logical, arrow, nullable, meaning, key=False, sensitivity="operational"):
    return {
        "name": name,
        "logical_type": logical,
        "arrow_type": arrow,
        "nullable": nullable,
        "meaning": meaning,
        "key_participation": key,
        "sensitivity": sensitivity,
        "timezone": "UTC" if logical == "timestamp_utc" else None,
        "missing_value_behavior": "null_with_availability_status" if nullable else "required",
    }


def cols(items, observation=True):
    result = [C(*item) if not isinstance(item, dict) else item for item in items]
    names = {col["name"] for col in result}
    if observation:
        for extra in OBS:
            if extra[0] not in names:
                result.append(C(*extra))
    return result


def load(name: str) -> dict:
    return json.loads((CONTRACTS / name).read_text(encoding="utf-8"))


def dump(name: str, payload: dict) -> None:
    (CONTRACTS / name).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def add_columns(columns: list[dict], extras: list[tuple]) -> list[dict]:
    names = {item["name"] for item in columns}
    envelope_names = {item[0] for item in OBS}
    insert_at = next((index for index, item in enumerate(columns) if item["name"] in envelope_names), len(columns))
    added = []
    for extra in extras:
        if extra[0] not in names:
            added.append(C(*extra))
    return columns[:insert_at] + added + columns[insert_at:]


def table_entry(name, domain, description, grain, classification, pk, natural, sources, history, sensitivity, consumers, columns):
    return {
        "classification": classification,
        "column_count": len(columns),
        "completeness_behavior": "Retain partial and unauthorized observations with explicit completeness.",
        "consumers": consumers,
        "deduplication_rule": "Keep independent observations. Deduplicate only identical event identities.",
        "description": description,
        "domain": domain,
        "foreign_keys": [],
        "historical_behavior": history,
        "implementation_phase": "DE-06F",
        "incremental_strategy": "Append new observations. Recompute affected current-state rows.",
        "natural_key": natural,
        "parent_keys": [],
        "partitioning": "none_unless_high_volume",
        "primary_key": pk,
        "publication": "related_key_csv",
        "row_grain": grain,
        "sensitivity": sensitivity,
        "source_authority_rule": "Preserve source observations. Canonical values are selected later by attribute authority.",
        "source_contracts": sources,
        "table_name": name,
    }


def main() -> None:
    catalog = load("table-catalog.json")
    columns = load("column-schemas.json")
    keys = load("entity-keys.json")
    phases = load("implementation-phases.json")
    mappings = load("source-mappings.json")
    relationships = load("relationships.json")

    columns["tables"]["capacity_utilization_observation"] = add_columns(
        columns["tables"]["capacity_utilization_observation"],
        [
            ("interval_end_at", "timestamp_utc", "timestamp[us, UTC]", True, "Interval end when supplied or derived from duration."),
            ("observation_duration_seconds", "integer", "int64", True, "Observation duration in seconds."),
            ("provisioned_minutes", "integer", "int64", True, "Source-reported provisioned minutes."),
            ("observed_minutes", "integer", "int64", True, "Source-reported observed minutes."),
            ("utilization_pct", "float", "float64", True, "Source-reported utilization percentage."),
            ("utilization_unit", "string", "utf8", True, "Unit of the utilization measurement."),
            ("interactive_operations", "integer", "int64", True, "Interactive operation count."),
            ("background_operations", "integer", "int64", True, "Background operation count."),
            ("normal_operations", "integer", "int64", True, "Normal operation count."),
            ("telemetry_observed", "boolean", "bool", True, "Whether telemetry was observed for the interval."),
            ("sku_name", "string", "utf8", True, "Capacity SKU when acquired."),
            ("provisioned_capacity_units", "float", "float64", True, "Provisioned capacity units when supplied."),
            ("consumed_capacity_unit_seconds", "float", "float64", True, "Consumed capacity unit seconds when supplied."),
            ("provisioned_capacity_unit_seconds", "float", "float64", True, "Provisioned capacity unit seconds when derivable."),
            ("measurement_origin", "string", "utf8", True, "Source contract that supplied the measurements."),
            ("throttling_classification", "string", "utf8", True, "Interval throttling classification from source counts."),
        ],
    )
    columns["tables"]["report_model_binding"] = add_columns(
        columns["tables"]["report_model_binding"],
        [
            ("effective_start_at", "timestamp_utc", "timestamp[us, UTC]", True, "Authoritative effective start when supplied."),
            ("effective_end_at", "timestamp_utc", "timestamp[us, UTC]", True, "Authoritative effective end when supplied."),
        ],
    )
    columns["tables"]["gateway_availability_interval"] = add_columns(
        columns["tables"]["gateway_availability_interval"],
        [("interval_end_at", "timestamp_utc", "timestamp[us, UTC]", True, "Interval end when supplied.")],
    )
    columns["tables"]["license_sku"] = add_columns(
        columns["tables"]["license_sku"],
        [
            ("capability_status", "string", "utf8", True, "Source-reported SKU capability status."),
            ("consumed_units", "integer", "int64", True, "Source-reported consumed units."),
            ("enabled_units", "integer", "int64", True, "Source-reported enabled prepaid units."),
        ],
    )
    # license_sku currently has no observation envelope; keep that grain.
    columns["tables"]["user_license_assignment"] = add_columns(
        columns["tables"]["user_license_assignment"],
        [("assigned_by_group_id", "string", "utf8", True, "Group that assigned the SKU when supplied.")],
    )
    columns["tables"]["legacy_silver_compat_map"] = cols(
        [
            ("compat_map_id", "string", "utf8", False, "Compatibility map key.", True),
            ("legacy_table", "string", "utf8", False, "Legacy Silver table."),
            ("legacy_attribute", "string", "utf8", False, "Legacy Silver attribute."),
            ("legacy_grain", "string", "utf8", False, "Legacy grain."),
            ("silver_v2_table", "string", "utf8", True, "Silver v2 table."),
            ("silver_v2_attribute", "string", "utf8", True, "Silver v2 attribute."),
            ("silver_v2_grain", "string", "utf8", True, "Silver v2 grain."),
            ("required_relationship", "string", "utf8", True, "Required relationship."),
            ("required_historical_context", "string", "utf8", True, "Required historical context."),
            ("required_filter", "string", "utf8", True, "Required filter."),
            ("required_transformation", "string", "utf8", True, "Required transformation."),
            ("completeness_semantics", "string", "utf8", True, "Completeness semantics."),
            ("compatibility_classification", "string", "utf8", False, "Compatibility classification."),
            ("semantic_difference", "string", "utf8", True, "Known semantic difference."),
            ("validation_status", "string", "utf8", False, "Validation status."),
            ("proposed_table", "string", "utf8", True, "Compatibility alias retained from the original contract."),
            ("mapping_status", "string", "utf8", True, "Compatibility alias retained from the original contract."),
        ],
        observation=False,
    )

    new_tables = {
        "observation_temporal_evidence": {
            "catalog": table_entry(
                "observation_temporal_evidence",
                "quality",
                "Authoritative temporal evidence for one Bronze observation.",
                "one temporal evidence row per observation",
                "entity_observation",
                ["temporal_evidence_id"],
                ["source_observation_id"],
                ["framework"],
                "append_observation",
                "operational",
                ["all"],
                [],
            ),
            "columns": cols(
                [
                    ("temporal_evidence_id", "string", "utf8", False, "Temporal evidence key.", True),
                    ("source_id", "string", "utf8", True, "Source contract."),
                    ("source_observation_time", "timestamp_utc", "timestamp[us, UTC]", True, "When the source state was observed."),
                    ("source_modified_at", "timestamp_utc", "timestamp[us, UTC]", True, "Source-reported modification time when supplied."),
                    ("snapshot_time", "timestamp_utc", "timestamp[us, UTC]", True, "Snapshot time when supplied."),
                    ("effective_start_at", "timestamp_utc", "timestamp[us, UTC]", True, "Authoritative effective start when supplied."),
                    ("effective_end_at", "timestamp_utc", "timestamp[us, UTC]", True, "Authoritative effective end when supplied."),
                    ("event_at", "timestamp_utc", "timestamp[us, UTC]", True, "Event occurrence time when the observation is an event."),
                    ("interval_start_at", "timestamp_utc", "timestamp[us, UTC]", True, "Interval start when supplied."),
                    ("interval_end_at", "timestamp_utc", "timestamp[us, UTC]", True, "Interval end when supplied."),
                    ("timing_version", "string", "utf8", False, "Temporal contract version."),
                    ("authoritative", "boolean", "bool", False, "Whether this row is the authoritative timing representation."),
                ]
            ),
            "sources": ["framework"],
        },
        "incident_observation": {
            "catalog": table_entry(
                "incident_observation",
                "governance",
                "Incident state observation.",
                "one incident observation",
                "entity_observation",
                ["incident_observation_id"],
                ["incident_id", "source_observation_id"],
                ["supplementary.incidents"],
                "append_observation",
                "operational",
                ["observability"],
                [],
            ),
            "columns": cols(
                [
                    ("incident_observation_id", "string", "utf8", False, "Incident observation key.", True),
                    ("incident_id", "string", "utf8", False, "Native incident identifier.", True),
                    ("native_status", "string", "utf8", True, "Source-reported incident status."),
                    ("normalized_status", "string", "utf8", True, "Normalized incident status."),
                    ("severity", "integer", "int32", True, "Native severity."),
                    ("normalized_severity", "string", "utf8", True, "Normalized severity."),
                    ("opened_at", "timestamp_utc", "timestamp[us, UTC]", True, "Opened time."),
                    ("resolved_at", "timestamp_utc", "timestamp[us, UTC]", True, "Resolved time when supplied."),
                    ("reopened", "boolean", "bool", True, "Whether this observation reopens the incident."),
                    ("category", "string", "utf8", True, "Incident category."),
                    ("affected_resource_id", "string", "utf8", True, "Affected resource when supplied."),
                    ("impact", "string", "utf8", True, "Source-reported impact."),
                    ("effective_at", "timestamp_utc", "timestamp[us, UTC]", True, "Effective time of this state."),
                    ("duplicate_of", "string", "utf8", True, "Duplicate incident reference when supplied."),
                ]
            ),
            "sources": ["supplementary.incidents"],
        },
        "license_service_plan": {
            "catalog": table_entry(
                "license_service_plan",
                "licensing",
                "SKU to service plan relationship.",
                "one SKU service plan observation",
                "entity_observation",
                ["service_plan_observation_id"],
                ["sku_id", "service_plan_id", "source_observation_id"],
                ["graph.subscribed_skus"],
                "append_observation",
                "operational",
                ["finops"],
                [],
            ),
            "columns": cols(
                [
                    ("service_plan_observation_id", "string", "utf8", False, "Service plan observation key.", True),
                    ("sku_id", "string", "utf8", True, "SKU identifier."),
                    ("service_plan_id", "string", "utf8", True, "Service plan identifier."),
                    ("service_plan_name", "string", "utf8", True, "Service plan name."),
                    ("provisioning_status", "string", "utf8", True, "Source-reported provisioning status."),
                    ("applies_to", "string", "utf8", True, "Source-reported applies-to value."),
                ]
            ),
            "sources": ["graph.subscribed_skus"],
        },
        "principal_service_plan_observation": {
            "catalog": table_entry(
                "principal_service_plan_observation",
                "licensing",
                "Principal service plan entitlement observation.",
                "one principal SKU service plan observation",
                "entity_observation",
                ["principal_service_plan_id"],
                ["principal_id", "sku_id", "service_plan_id", "source_observation_id"],
                ["graph.user_license_assignments", "graph.license_details"],
                "append_observation",
                "confidential",
                ["finops"],
                [],
            ),
            "columns": cols(
                [
                    ("principal_service_plan_id", "string", "utf8", False, "Principal service plan key.", True),
                    ("principal_id", "string", "utf8", True, "Principal identifier."),
                    ("sku_id", "string", "utf8", True, "SKU identifier."),
                    ("service_plan_id", "string", "utf8", True, "Service plan identifier."),
                    ("service_plan_name", "string", "utf8", True, "Service plan name."),
                    ("plan_state", "string", "utf8", True, "disabled, enabled, unknown, or unsupported."),
                    ("assignment_source", "string", "utf8", True, "Assignment origin."),
                ],
            ),
            "sources": ["graph.user_license_assignments", "graph.license_details"],
        },
    }

    existing = {item["table_name"] for item in catalog["tables"]}
    for name, spec in new_tables.items():
        spec["catalog"]["column_count"] = len(spec["columns"])
        columns["tables"][name] = spec["columns"]
        keys["tables"][name] = {
            "foreign_keys": [],
            "natural_key": spec["catalog"]["natural_key"],
            "parent_keys": [],
            "primary_key": spec["catalog"]["primary_key"],
        }
        phases["phases"][name] = "DE-06F"
        mappings["tables"][name] = spec["sources"]
        if name not in existing:
            catalog["tables"].append(spec["catalog"])

    for item in catalog["tables"]:
        name = item["table_name"]
        item["column_count"] = len(columns["tables"][name])
        if name == "legacy_silver_compat_map":
            item["description"] = "Attribute-level mapping from legacy Silver to Silver v2."
            item["natural_key"] = ["legacy_table", "legacy_attribute"]
            keys["tables"][name]["natural_key"] = ["legacy_table", "legacy_attribute"]

    phases["phases"]["legacy_silver_compat_map"] = "DE-06F"
    catalog["contract_status"] = "approved_de06f"
    catalog["tables"] = sorted(catalog["tables"], key=lambda item: item["table_name"])
    columns["contract_status"] = "approved_de06f"
    keys["contract_status"] = "approved_de06f"
    phases["contract_status"] = "approved_de06f"
    mappings["contract_status"] = "approved_de06f"

    relationships["relationships"].extend(
        [
            {"from_table": "observation_temporal_evidence", "to_table": "evidence_lineage", "type": "observation_temporal_evidence"},
            {"from_table": "incident_observation", "to_table": "incident", "type": "incident_history"},
            {"from_table": "license_service_plan", "to_table": "license_sku", "type": "sku_service_plan"},
            {"from_table": "principal_service_plan_observation", "to_table": "user_license_assignment", "type": "principal_service_plan"},
        ]
    )

    dump("table-catalog.json", catalog)
    dump("column-schemas.json", columns)
    dump("entity-keys.json", keys)
    dump("implementation-phases.json", phases)
    dump("source-mappings.json", mappings)
    dump("relationships.json", relationships)
    print(json.dumps({"tables": len(catalog["tables"]), "added": sorted(new_tables)}, indent=2))


if __name__ == "__main__":
    main()
