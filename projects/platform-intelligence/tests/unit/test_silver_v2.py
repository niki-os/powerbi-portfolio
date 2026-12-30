"""Unit tests for Silver v2 identity, contracts, and history helpers."""

from __future__ import annotations

from pathlib import Path

from platform_intelligence.silver_v2.contracts import load_contracts, validate_contracts
from platform_intelligence.silver_v2.history import latest_by
from platform_intelligence.silver_v2.identity import entity_key, observation_key
from platform_intelligence.silver_v2.reconciliation import reconcile_workspace_current

ROOT = Path(__file__).resolve().parents[2]


def test_contracts_load_and_include_de06b_tables():
    contracts = load_contracts(ROOT)
    validate_contracts(contracts)
    assert contracts["phases"]["phases"]["workspace"] == "DE-06B"
    assert "workspace_observation" in contracts["columns"]["tables"]


def test_identity_is_deterministic_and_tenant_scoped():
    first = entity_key("kinfield-fictional", "workspace", "abc")
    second = entity_key("kinfield-fictional", "workspace", "abc")
    other_tenant = entity_key("other-tenant", "workspace", "abc")
    other_type = entity_key("kinfield-fictional", "report", "abc")
    assert first == second
    assert first != other_tenant
    assert first != other_type


def test_display_names_are_not_identity():
    left = entity_key("kinfield-fictional", "report", "id-1")
    right = entity_key("kinfield-fictional", "report", "id-2")
    assert left != right


def test_observation_identity_differs_from_entity_identity():
    entity = entity_key("kinfield-fictional", "workspace", "abc")
    observation = observation_key("workspace_observation", entity, "obs-1", "fabric.admin_workspaces")
    assert entity != observation


def test_historical_cutoff_excludes_later_rows():
    rows = [
        {"workspace_key": "w1", "source_id": "fabric.admin_workspaces", "evidence_availability_at": "2026-12-14T12:00:00Z", "workspace_name": "Old"},
        {"workspace_key": "w1", "source_id": "fabric.admin_workspaces", "evidence_availability_at": "2026-12-16T12:00:00Z", "workspace_name": "New"},
    ]
    selected = latest_by(rows, ("workspace_key", "source_id"), "2026-12-15T00:00:00Z")
    assert len(selected) == 1
    assert selected[0]["workspace_name"] == "Old"


def test_reconciliation_uses_fallback_without_erasing_preferred_name():
    rows = [
        {
            "workspace_key": "w1",
            "source_id": "fabric.admin_workspaces",
            "completeness_status": "complete",
            "workspace_name": "Preferred",
            "capacity_id": None,
            "is_on_dedicated_capacity": None,
            "evidence_availability_at": "2026-12-15T12:00:00Z",
        },
        {
            "workspace_key": "w1",
            "source_id": "powerbi.workspace_scanner",
            "completeness_status": "complete",
            "workspace_name": "Fallback",
            "capacity_id": "cap-1",
            "is_on_dedicated_capacity": True,
            "evidence_availability_at": "2026-12-15T12:00:00Z",
        },
    ]
    current = reconcile_workspace_current(rows)
    assert current[0]["workspace_name"] == "Preferred"
    assert current[0]["capacity_id"] == "cap-1"
    assert current[0]["reconciliation_status"] == "conflicting"
