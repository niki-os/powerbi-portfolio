"""DuckDB exploration over Silver v2 Parquet tables."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pyarrow as pa

from platform_intelligence.silver_v2.reconciliation import reconcile_workspace_current
from platform_intelligence.silver_v2.storage import table_to_rows


VIEWS = {
    "current_workspace_inventory": """
        SELECT w.workspace_id, c.workspace_name, c.workspace_type, c.workspace_state, c.capacity_id, c.source_id, c.completeness_status, c.evidence_availability_at
        FROM workspace w
        JOIN current_workspace_observation c ON c.workspace_key = w.workspace_key
    """,
    "current_capacity_inventory": """
        SELECT cap.capacity_id, obs.capacity_name, obs.sku_name, obs.capacity_state, obs.region_name, obs.completeness_status
        FROM capacity cap
        JOIN (
            SELECT * EXCLUDE (rn) FROM (
                SELECT *, ROW_NUMBER() OVER (PARTITION BY capacity_key ORDER BY evidence_availability_at DESC, source_observation_id DESC) AS rn
                FROM capacity_observation
            ) ranked WHERE rn = 1
        ) obs ON obs.capacity_key = cap.capacity_key
    """,
    "current_artifact_inventory": """
        SELECT a.artifact_id, a.artifact_type, obs.artifact_name, obs.workspace_key, obs.source_id, obs.completeness_status
        FROM artifact a
        JOIN (
            SELECT * EXCLUDE (rn) FROM (
                SELECT *, ROW_NUMBER() OVER (PARTITION BY artifact_key, source_id ORDER BY evidence_availability_at DESC, source_observation_id DESC) AS rn
                FROM artifact_observation
            ) ranked WHERE rn = 1
        ) obs ON obs.artifact_key = a.artifact_key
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
        SELECT p.principal_id, p.principal_type, o.display_name, o.user_principal_name, o.account_enabled
        FROM directory_principal p
        JOIN (
            SELECT * EXCLUDE (rn) FROM (
                SELECT *, ROW_NUMBER() OVER (PARTITION BY principal_key ORDER BY evidence_availability_at DESC, source_observation_id DESC) AS rn
                FROM directory_principal_observation
            ) ranked WHERE rn = 1
        ) o ON o.principal_key = p.principal_key
    """,
    "direct_group_membership": "SELECT * FROM group_membership_observation WHERE membership_kind = 'direct'",
    "workspace_role_assignments": """
        SELECT w.workspace_id, r.principal_id, r.principal_key, r.principal_type, r.workspace_role, r.completeness_status
        FROM workspace_role_assignment r
        JOIN workspace w ON w.workspace_key = r.workspace_key
    """,
    "artifact_permissions": """
        SELECT a.artifact_id, a.artifact_type, p.principal_id, p.access_right, p.evidence_source, p.completeness_status
        FROM artifact_permission_assignment p
        JOIN artifact a ON a.artifact_key = p.artifact_key
    """,
}


def connect(table_dir: Path):
    connection = duckdb.connect(database=":memory:")
    try:
        connection.execute("SET TimeZone='UTC'")
    except Exception:
        pass
    for path in sorted(table_dir.glob("*.parquet")):
        connection.execute(f"CREATE VIEW {path.stem} AS SELECT * FROM read_parquet('{path.as_posix()}')")
    workspace_rows = []
    if (table_dir / "workspace_observation.parquet").is_file():
        workspace_rows = table_to_rows(connection.sql("SELECT * FROM workspace_observation").to_arrow_table())
    current = reconcile_workspace_current(workspace_rows)
    if current:
        connection.register("current_workspace_observation", pa.Table.from_pylist(current))
    else:
        connection.execute("CREATE TABLE current_workspace_observation AS SELECT * FROM workspace_observation WHERE 1=0")
    for name, sql in VIEWS.items():
        try:
            connection.execute(f"CREATE VIEW {name} AS {sql}")
        except Exception:
            continue
    return connection


def query(table_dir: Path, sql: str) -> list[dict]:
    connection = connect(table_dir)
    try:
        return table_to_rows(connection.sql(sql).to_arrow_table())
    finally:
        connection.close()
