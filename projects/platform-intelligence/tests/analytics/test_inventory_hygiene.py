"""Inventory Hygiene diagnostic foundation checks."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.gold.inventory_diagnostics import age_bucket_for, evaluate_ownership
from validation.reference_inventory import age_bucket


PROJECT = Path(__file__).resolve().parents[2]


def test_age_bucket_boundaries() -> None:
    cases = {
        0: "le_30",
        30: "le_30",
        31: "d31_60",
        60: "d31_60",
        61: "d61_90",
        90: "d61_90",
        91: "d91_180",
        180: "d91_180",
        181: "d181_365",
        365: "d181_365",
        366: "gt_365",
        None: "unknown",
        -1: "unknown",
    }
    for age, key in cases.items():
        assert age_bucket_for(age)["age_bucket_key"] == key
        assert age_bucket(age) == key


def test_mixed_owners_are_not_orphaned_when_one_owner_is_valid() -> None:
    result = evaluate_ownership(
        [
            {"owner_kind": "user", "owner_status": "departed", "owner_principal_id": "departed-owner"},
            {"owner_kind": "user", "owner_status": "active", "owner_principal_id": "active-owner"},
        ],
        True,
    )
    assert result["official_orphan"] is False
    assert result["ownership_classification_key"] == "valid_active_employee"
    assert result["valid_owner_count"] == 1
    assert result["invalid_owner_count"] == 1
    assert result["no_active_employee_owner"] is False


def test_approved_non_person_owner_is_valid_and_lacks_active_employee() -> None:
    result = evaluate_ownership(
        [{"owner_kind": "service", "owner_status": "active", "owner_principal_id": "svc-refresh"}],
        True,
    )
    assert result["official_orphan"] is False
    assert result["ownership_classification_key"] == "valid_approved_non_person"
    assert result["no_active_employee_owner"] is True


def test_missing_ownership_is_not_a_confirmed_orphan() -> None:
    result = evaluate_ownership([], True)
    assert result["official_orphan"] is False
    assert result["ownership_classification_key"] == "insufficient_evidence"
    assert result["ownership_evidence_status"] == "missing_ownership"


def test_canonical_diagnostics_reconcile(analytics_output) -> None:
    gold = analytics_output / "gold"
    inventory = pq.read_table(gold / "FactInventoryItem.parquet").to_pylist()
    freshness = pq.read_table(gold / "FactModelFreshness.parquet").to_pylist()
    kpis = {
        (row["assessment_date"], row["assessment_version"], row["kpi_id"]): row
        for row in pq.read_table(gold / "FactAssessmentKPI.parquet").to_pylist()
    }
    december = [row for row in inventory if row["assessment_date"] == "2026-12-15"]
    unused = kpis[("2026-12-15", "kinfield-assessment-1", "unused_content_rate")]
    stale = kpis[("2026-12-15", "kinfield-assessment-1", "stale_content_rate")]
    orphan = kpis[("2026-12-15", "kinfield-assessment-1", "orphaned_content_rate")]
    assert sum(1 for row in december if row["usage_classification_key"] == "eligible_unused") == int(unused["numerator"])
    assert sum(1 for row in december if row["unused_kpi_eligible"]) == int(unused["denominator"])
    models = [row for row in freshness if row["assessment_date"] == "2026-12-15"]
    assert sum(1 for row in models if row["stale_status"]) == int(stale["numerator"])
    assert sum(1 for row in models if row["refresh_kpi_eligible"]) == int(stale["denominator"])
    assert sum(1 for row in december if row["official_orphan"]) == int(orphan["numerator"])
    assert sum(1 for row in december if row["ownership_assessed"]) == int(orphan["denominator"])
    original = [row for row in inventory if row["assessment_version"] == "kinfield-assessment-1" and row["assessment_date"] == "2026-08-31"]
    restated = [row for row in inventory if row["assessment_version"] == "kinfield-assessment-1-restated"]
    assert all(row["usage_classification_key"] != "eligible_unused" for row in original)
    assert any(row["usage_classification_key"] == "eligible_unused" for row in restated)
    assert {row["age_bucket_key"] for row in december} <= {"le_30", "d31_60", "d61_90", "d91_180", "d181_365", "gt_365", "unknown"}
    populated = {row["age_bucket_key"] for row in december}
    assert {"le_30", "d31_60", "d61_90", "d91_180", "d181_365", "gt_365"} <= populated
    counts = {}
    for row in december:
        counts[row["age_bucket_key"]] = counts.get(row["age_bucket_key"], 0) + 1
    assert min(counts[key] for key in ("le_30", "d31_60", "d61_90", "d91_180", "d181_365", "gt_365")) >= 3
    assert len(set(counts[key] for key in ("le_30", "d31_60", "d61_90", "d91_180", "d181_365", "gt_365"))) > 1
    assert date.fromisoformat("2026-12-15")


def test_export_inventory_tables_exist() -> None:
    sample = PROJECT / "sample-data"
    for name in [
        "DimAgeBucket",
        "DimUsageClassification",
        "DimOwnershipClassification",
        "DimFreshnessClassification",
        "DimItemType",
        "DimAssessmentWorkspace",
        "DimModelWorkspace",
        "FactInventoryItem",
        "FactItemOwner",
        "FactModelFreshness",
        "FactReportModelBinding",
    ]:
        assert (sample / f"{name}.csv").is_file()
    manifest = json.loads((sample / "export-manifest.json").read_text(encoding="utf-8"))
    assert "FactInventoryItem" in manifest["tables"]
