"""Reusable Silver quality checks."""

from __future__ import annotations

from platform_intelligence.silver_v2.contracts import validate_rows
from platform_intelligence.silver_v2.identity import observation_key


def issue(run_id: str, table_name: str, rule_name: str, severity: str, condition: str, tenant_id: str, observation_id: str, available: str, lineage_id: str) -> dict:
    return {
        "issue_id": observation_key("issue", table_name, rule_name, condition, observation_id),
        "table_name": table_name,
        "rule_name": rule_name,
        "severity": severity,
        "observed_condition": condition,
        "tenant_id": tenant_id,
        "source_observation_id": observation_id,
        "evidence_availability_at": available,
        "acquired_at": available,
        "completeness_status": "complete",
        "lineage_id": lineage_id,
        "transformation_run_id": run_id,
    }


def validate_tables(contracts: dict, tables: dict[str, list[dict]], implemented: list[str]) -> list[str]:
    failures = []
    for name in implemented:
        failures.extend(validate_rows(contracts, name, tables.get(name, [])))
    keys = {name: {tuple(row.get(col) for col in contracts["keys"]["tables"][name]["primary_key"]) for row in tables.get(name, [])} for name in implemented}
    for name in implemented:
        for fk in contracts["keys"]["tables"][name]["foreign_keys"]:
            ref = fk["ref_table"]
            if ref not in keys:
                continue
            for row in tables.get(name, []):
                value = row.get(fk["column"])
                if value is None:
                    continue
                if (value,) not in keys[ref] and fk["ref_column"] == contracts["keys"]["tables"][ref]["primary_key"][0]:
                    failures.append(f"{name}.{fk['column']} references missing {ref}.{fk['ref_column']}={value}")
    return failures
