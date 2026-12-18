"""Build Gold dimensions, facts, and KPI actuals from Silver."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.gold.kpis import calculate
from platform_intelligence.silver.build import _write


def _rows(path: Path) -> list[dict]:
    table = pq.read_table(path)
    if table.num_rows == 0 or table.column_names == ["_empty"]:
        return []
    return table.to_pylist()


def build_gold(silver_dir: Path, output_dir: Path, config: dict) -> dict:
    gold = output_dir / "gold"
    gold.mkdir(parents=True, exist_ok=True)
    kpi_rows, contributions, coverage_rows = calculate(silver_dir, config)
    last = config["assessment_dates"][-1]
    workspaces = [row for row in _rows(silver_dir / "workspace_snapshot.parquet") if row.get("snapshot_date") == last]
    reports = [row for row in _rows(silver_dir / "report_snapshot.parquet") if row.get("snapshot_date") == last]
    models = [row for row in _rows(silver_dir / "model_snapshot.parquet") if row.get("snapshot_date") == last]
    tables = {
        "DimAssessment": [
            {
                "assessment_date": day,
                "assessment_version": config["assessment_version"],
                "publication_time": config["publication_time"],
                "policy_version": config["policy_version"],
                "partial_month": day.endswith("-12-15"),
            }
            for day in config["assessment_dates"]
        ],
        "DimKPI": config["kpis"],
        "DimSubject": [
            {"subject_id": "inventory_content_hygiene", "subject_name": "Inventory & Content Hygiene"},
            {"subject_id": "governance_security", "subject_name": "Governance & Security"},
            {"subject_id": "semantic_model_data_health", "subject_name": "Semantic Model & Data Health"},
            {"subject_id": "reliability_operations", "subject_name": "Reliability & Operations"},
            {"subject_id": "usage_adoption", "subject_name": "Usage & Adoption Effectiveness"},
            {"subject_id": "finops_capacity", "subject_name": "FinOps & Capacity Management"},
        ],
        "DimEvidenceStatus": [
            {"evidence_status": "available"},
            {"evidence_status": "insufficient"},
            {"evidence_status": "unavailable"},
            {"evidence_status": "not_applicable"},
            {"evidence_status": "invalid"},
        ],
        "DimPolicyVersion": [{"policy_version": config["policy_version"], "assessment_version": config["assessment_version"]}],
        "DimDate": _dates(config["evidence_start"], config["evidence_end"]),
        "DimOrganization": [{"organization_id": "kinfield", "organization_name": "Kinfield", "currency": "demonstration_dollars"}],
        "DimWorkspace": workspaces,
        "DimContent": reports,
        "DimSemanticModel": models,
        "DimCapacity": [row for row in _rows(silver_dir / "capacity_snapshot.parquet") if row.get("snapshot_date") == last],
        "DimGateway": [row for row in _rows(silver_dir / "gateway_snapshot.parquet") if row.get("snapshot_date") == last],
        "DimUser": [row for row in _rows(silver_dir / "user_snapshot.parquet") if row.get("snapshot_date") == last],
        "FactInventorySnapshot": _rows(silver_dir / "workspace_snapshot.parquet"),
        "FactActivity": _rows(silver_dir / "activity_event.parquet"),
        "FactRefresh": _rows(silver_dir / "refresh_attempt.parquet"),
        "FactWorkspaceAccess": [row for row in _rows(silver_dir / "access_assignment.parquet") if row.get("evidence") == "workspace_access"],
        "FactItemPermission": _rows(silver_dir / "item_permission.parquet"),
        "FactIncident": _rows(silver_dir / "incident.parquet"),
        "FactGatewayAvailability": _rows(silver_dir / "gateway_interval.parquet"),
        "FactCapacityPerformance": _rows(silver_dir / "capacity_hour.parquet"),
        "FactLicenseExpenditure": _rows(silver_dir / "license_expenditure.parquet"),
        "FactCapacityExpenditure": _rows(silver_dir / "capacity_expenditure.parquet"),
        "FactIngestionExecution": _rows(silver_dir / "ingestion_execution.parquet"),
        "FactAssessmentKPI": kpi_rows,
        "FactKPIContribution": contributions,
        "FactEvidenceCoverage": coverage_rows,
        "BridgeReportModel": [
            {
                "snapshot_date": row.get("snapshot_date"),
                "report_id": row.get("report_id"),
                "model_id": row.get("dataset_id"),
                "workspace_id": row.get("workspace_id"),
            }
            for row in _rows(silver_dir / "report_snapshot.parquet")
            if row.get("dataset_id")
        ],
        "BridgeWorkspaceCapacity": [
            {
                "snapshot_date": row.get("snapshot_date"),
                "workspace_id": row.get("workspace_id"),
                "capacity_id": row.get("capacity_id"),
            }
            for row in _rows(silver_dir / "workspace_snapshot.parquet")
        ],
    }
    for name, rows in tables.items():
        _write(gold / f"{name}.parquet", rows)
        _write_csv(gold / f"{name}.csv", rows)
    summary = {
        "gold_tables": len(tables),
        "gold_rows": {name: len(rows) for name, rows in tables.items()},
        "kpi_rows": len(kpi_rows),
        "contribution_rows": len(contributions),
    }
    (gold / "gold-summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    matrix = {}
    for row in kpi_rows:
        matrix.setdefault(row["assessment_date"], {})[row["kpi_id"]] = {
            "actual_value": row["actual_value"],
            "evidence_status": row["evidence_status"],
            "numerator": row["numerator"],
            "denominator": row["denominator"],
            "official_eligible": row["official_eligible"],
            "evidence_coverage": row["evidence_coverage"],
        }
    (gold / "kpi-actual-matrix.json").write_text(json.dumps(matrix, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def _dates(start_text: str, end_text: str) -> list[dict]:
    cursor = date.fromisoformat(start_text)
    end = date.fromisoformat(end_text)
    rows = []
    while cursor <= end:
        rows.append(
            {
                "date": cursor.isoformat(),
                "year": cursor.year,
                "month": cursor.month,
                "day": cursor.day,
                "month_start": cursor.replace(day=1).isoformat(),
            }
        )
        cursor += timedelta(days=1)
    return rows


def _write_csv(path: Path, rows: list[dict]) -> None:
    import csv

    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    columns = sorted({key for row in rows for key in row})
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column) for column in columns})
