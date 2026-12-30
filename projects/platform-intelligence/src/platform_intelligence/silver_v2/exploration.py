"""DuckDB exploration over Silver v2 Parquet tables."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pyarrow as pa

from platform_intelligence.silver_v2.reconciliation import reconcile_named_current, reconcile_workspace_current
from platform_intelligence.silver_v2.storage import table_to_rows


VIEWS = {
    "entity_inventory_counts": """
        SELECT 'workspace' AS entity_kind, COUNT(*) AS entity_count FROM workspace
        UNION ALL SELECT 'artifact', COUNT(*) FROM artifact
        UNION ALL SELECT 'capacity', COUNT(*) FROM capacity
        UNION ALL SELECT 'directory_principal', COUNT(*) FROM directory_principal
        UNION ALL SELECT 'report', COUNT(*) FROM report
        UNION ALL SELECT 'semantic_model', COUNT(*) FROM semantic_model
    """,
    "historical_observation_counts": """
        SELECT 'workspace_observation' AS observation_kind, COUNT(*) AS observation_count FROM workspace_observation
        UNION ALL SELECT 'artifact_observation', COUNT(*) FROM artifact_observation
        UNION ALL SELECT 'capacity_observation', COUNT(*) FROM capacity_observation
        UNION ALL SELECT 'directory_principal_observation', COUNT(*) FROM directory_principal_observation
        UNION ALL SELECT 'report_observation', COUNT(*) FROM report_observation
        UNION ALL SELECT 'semantic_model_observation', COUNT(*) FROM semantic_model_observation
        UNION ALL SELECT 'group_membership_observation', COUNT(*) FROM group_membership_observation
    """,
    "current_workspace_inventory": """
        SELECT w.workspace_id, c.workspace_name, c.workspace_type, c.workspace_state, c.capacity_id, c.source_id, c.name_source_id, c.capacity_source_id, c.reconciliation_status, c.completeness_status, c.evidence_availability_at
        FROM workspace w
        JOIN current_workspace_observation c ON c.workspace_key = w.workspace_key
    """,
    "current_capacity_inventory": """
        SELECT cap.capacity_id, obs.capacity_name, obs.sku_name, obs.capacity_state, obs.region_name, obs.completeness_status, obs.source_observation_id
        FROM capacity cap
        JOIN (
            SELECT * EXCLUDE (rn) FROM (
                SELECT *, ROW_NUMBER() OVER (PARTITION BY capacity_key ORDER BY evidence_availability_at DESC, source_observation_id DESC) AS rn
                FROM capacity_observation
            ) ranked WHERE rn = 1
        ) obs ON obs.capacity_key = cap.capacity_key
    """,
    "current_artifact_inventory": """
        SELECT a.artifact_id, a.artifact_type, c.artifact_name, c.workspace_key, c.name_source_id, c.reconciliation_status, c.completeness_status
        FROM artifact a
        JOIN current_artifact_observation c ON c.artifact_key = a.artifact_key
    """,
    "current_report_inventory": """
        SELECT r.report_id, c.report_name, c.dataset_id, c.dataset_workspace_id, c.workspace_key, c.completeness_status, c.source_observation_id
        FROM report r
        JOIN (
            SELECT * EXCLUDE (rn) FROM (
                SELECT *, ROW_NUMBER() OVER (PARTITION BY report_key ORDER BY evidence_availability_at DESC, source_observation_id DESC) AS rn
                FROM report_observation
            ) ranked WHERE rn = 1
        ) c ON c.report_key = r.report_key
    """,
    "current_semantic_model_inventory": """
        SELECT m.model_id, c.model_name, c.configured_by, c.target_storage_mode, c.workspace_key, c.completeness_status, c.source_observation_id
        FROM semantic_model m
        JOIN (
            SELECT * EXCLUDE (rn) FROM (
                SELECT *, ROW_NUMBER() OVER (PARTITION BY model_key ORDER BY evidence_availability_at DESC, source_observation_id DESC) AS rn
                FROM semantic_model_observation
            ) ranked WHERE rn = 1
        ) c ON c.model_key = m.model_key
    """,
    "workspace_capacity_placement": """
        SELECT w.workspace_id, c.workspace_name, c.capacity_id, cap.capacity_name,
               CASE
                 WHEN c.capacity_id IS NULL AND c.is_on_dedicated_capacity IS TRUE THEN 'unresolved'
                 WHEN c.capacity_id IS NULL THEN 'unknown'
                 WHEN c.is_on_dedicated_capacity IS TRUE THEN 'dedicated'
                 WHEN c.is_on_dedicated_capacity IS FALSE THEN 'shared'
                 ELSE 'unknown'
               END AS placement_kind
        FROM workspace w
        JOIN current_workspace_observation c ON c.workspace_key = w.workspace_key
        LEFT JOIN current_capacity_inventory cap ON cap.capacity_id = c.capacity_id
    """,
    "directory_principal_lookup": """
        SELECT p.principal_id, p.principal_type, o.display_name, o.user_principal_name, o.account_enabled, o.source_observation_id
        FROM directory_principal p
        JOIN (
            SELECT * EXCLUDE (rn) FROM (
                SELECT *, ROW_NUMBER() OVER (PARTITION BY principal_key ORDER BY evidence_availability_at DESC, source_observation_id DESC) AS rn
                FROM directory_principal_observation
            ) ranked WHERE rn = 1
        ) o ON o.principal_key = p.principal_key
    """,
    "direct_group_membership": "SELECT * FROM group_membership_observation WHERE membership_kind = 'direct'",
    "current_direct_group_membership": """
        SELECT m.*
        FROM group_membership_observation m
        JOIN current_membership_snapshot s
          ON s.group_principal_key = m.group_principal_key
         AND s.source_observation_id = m.source_observation_id
        WHERE m.membership_kind = 'direct'
          AND s.current_membership_status IN ('complete', 'complete_empty')
    """,
    "current_membership_completeness": "SELECT * FROM current_membership_snapshot",
    "workspace_role_assignments": """
        SELECT w.workspace_id, r.principal_id, r.principal_key, r.principal_type, r.workspace_role, r.completeness_status, r.source_observation_id, r.evidence_availability_at
        FROM workspace_role_assignment r
        JOIN workspace w ON w.workspace_key = r.workspace_key
    """,
    "artifact_permissions": """
        SELECT a.artifact_id, a.artifact_type, p.principal_id, p.access_right, p.evidence_source, p.completeness_status, p.source_observation_id
        FROM artifact_permission_assignment p
        JOIN artifact a ON a.artifact_key = p.artifact_key
    """,
    "unresolved_references": "SELECT * FROM unresolved_principal",
    "incomplete_evidence": """
        SELECT scope_kind, scope_key, completeness_status, source_observation_id, evidence_availability_at
        FROM completeness_record
        WHERE completeness_status NOT IN ('complete', 'complete_empty', 'not_applicable')
    """,
    "artifact_observation_inventory": """
        SELECT a.artifact_id, a.artifact_type, obs.artifact_name, obs.workspace_key, obs.source_id, obs.completeness_status, obs.evidence_availability_at, obs.source_observation_id
        FROM artifact a
        JOIN artifact_observation obs ON obs.artifact_key = a.artifact_key
    """,
}


def _register_rows(connection, name: str, rows: list[dict], empty_sql: str) -> None:
    if rows:
        connection.register(name, pa.Table.from_pylist(rows))
    else:
        connection.execute(f"CREATE TABLE {name} AS {empty_sql}")


def _membership_snapshot(connection) -> list[dict]:
    principals = table_to_rows(connection.sql("SELECT principal_key, principal_id FROM directory_principal WHERE principal_type = 'Group'").to_arrow_table())
    completeness = table_to_rows(connection.sql("SELECT * FROM completeness_record WHERE scope_kind = 'relationship'").to_arrow_table())
    membership = table_to_rows(connection.sql("SELECT * FROM group_membership_observation WHERE membership_kind = 'direct'").to_arrow_table())
    snapshots = []
    for group in principals:
        related = [row for row in completeness if row.get("scope_kind") == "relationship" and row.get("scope_key") == group["principal_id"]]
        related.sort(key=lambda row: (row.get("evidence_availability_at") or "", row.get("source_observation_id") or ""))
        latest = related[-1] if related else None
        latest_members = [row for row in membership if row.get("group_principal_key") == group["principal_key"]]
        latest_members.sort(key=lambda row: (row.get("evidence_availability_at") or "", row.get("source_observation_id") or ""))
        source_observation_id = None
        if latest and latest.get("completeness_status") in {"complete", "complete_empty"}:
            source_observation_id = latest.get("source_observation_id")
        elif latest_members:
            source_observation_id = latest_members[-1].get("source_observation_id")
        snapshots.append({
            "group_principal_key": group["principal_key"],
            "group_principal_id": group["principal_id"],
            "current_membership_status": None if latest is None else latest.get("completeness_status"),
            "source_observation_id": source_observation_id,
            "evidence_availability_at": None if latest is None else latest.get("evidence_availability_at"),
            "prior_membership_confirmed_as_current": False if latest and latest.get("completeness_status") not in {"complete", "complete_empty"} else True,
        })
    return snapshots


def connect(table_dir: Path, cutoff: str | None = None):
    connection = duckdb.connect(database=":memory:")
    try:
        connection.execute("SET TimeZone='UTC'")
    except Exception:
        pass
    for path in sorted(table_dir.glob("*.parquet")):
        connection.execute(f"CREATE VIEW {path.stem}_all AS SELECT * FROM read_parquet('{path.as_posix()}')")
        columns = [row[0] for row in connection.sql(f"DESCRIBE {path.stem}_all").fetchall()]
        if cutoff and "evidence_availability_at" in columns:
            connection.execute(
                f"CREATE VIEW {path.stem} AS SELECT * FROM {path.stem}_all WHERE evidence_availability_at IS NULL OR evidence_availability_at <= TIMESTAMPTZ '{cutoff}'"
            )
        else:
            connection.execute(f"CREATE VIEW {path.stem} AS SELECT * FROM {path.stem}_all")
    workspace_rows = []
    artifact_rows = []
    if (table_dir / "workspace_observation.parquet").is_file():
        workspace_rows = table_to_rows(connection.sql("SELECT * FROM workspace_observation").to_arrow_table())
    if (table_dir / "artifact_observation.parquet").is_file():
        artifact_rows = table_to_rows(connection.sql("SELECT * FROM artifact_observation").to_arrow_table())
    current = reconcile_workspace_current(workspace_rows, cutoff)
    artifacts = reconcile_named_current(artifact_rows, "artifact_key", "artifact_name", ("fabric.items", "fabric.admin_items"), "powerbi.workspace_scanner", cutoff)
    _register_rows(connection, "current_workspace_observation", current, "SELECT * FROM workspace_observation WHERE 1=0")
    _register_rows(connection, "current_artifact_observation", artifacts, "SELECT * FROM artifact_observation WHERE 1=0")
    try:
        snapshots = _membership_snapshot(connection)
    except Exception:
        snapshots = []
    _register_rows(
        connection,
        "current_membership_snapshot",
        snapshots,
        "SELECT NULL::VARCHAR AS group_principal_key, NULL::VARCHAR AS group_principal_id, NULL::VARCHAR AS current_membership_status, NULL::VARCHAR AS source_observation_id, NULL::VARCHAR AS evidence_availability_at, NULL::BOOLEAN AS prior_membership_confirmed_as_current WHERE 1=0",
    )
    for name, sql in VIEWS.items():
        try:
            connection.execute(f"CREATE VIEW {name} AS {sql}")
        except Exception:
            continue
    return connection


def query(table_dir: Path, sql: str, cutoff: str | None = None) -> list[dict]:
    connection = connect(table_dir, cutoff)
    try:
        return table_to_rows(connection.sql(sql).to_arrow_table())
    finally:
        connection.close()
