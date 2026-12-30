"""Independent DE-06B validation against Bronze payloads and Silver output."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.bronze_reader_v2 import BronzeEvidenceReader
from platform_intelligence.silver_v2.identity import entity_key
from platform_intelligence.silver_v2.storage import table_to_rows


def payload(reader: BronzeEvidenceReader, source_id: str) -> list[dict]:
    loaded = []
    for observation in reader.enumerate():
        if observation.get("source_id") != source_id:
            continue
        if (observation.get("outcome") or {}).get("completeness") != "complete":
            continue
        body = json.loads(reader.get_payload(observation["observation_id"]).decode("utf-8"))
        loaded.append({"observation": observation, "payload": body})
    return loaded


def main(argv: list[str]) -> int:
    project = Path(argv[1]).resolve()
    bronze = Path(argv[2]).resolve()
    silver = Path(argv[3]).resolve()
    reader = BronzeEvidenceReader(bronze)
    tables = {path.stem: table_to_rows(pq.read_table(path)) for path in (silver / "tables").glob("*.parquet")}
    failures = []

    scanner = next(item["payload"] for item in payload(reader, "powerbi.workspace_scanner") if isinstance(item["payload"], dict) and "workspaces" in item["payload"])
    expected_workspaces = {item["id"] for item in scanner["workspaces"]}
    actual_workspaces = {row["workspace_id"] for row in tables["workspace"]}
    if expected_workspaces != actual_workspaces:
        failures.append(f"workspace identities {actual_workspaces} != {expected_workspaces}")

    expected_reports = {report["id"] for workspace in scanner["workspaces"] for report in workspace.get("reports") or []}
    actual_reports = {row["report_id"] for row in tables["report"]}
    if expected_reports != actual_reports:
        failures.append(f"report identities {sorted(actual_reports)} != {sorted(expected_reports)}")

    expected_models = {model["id"] for workspace in scanner["workspaces"] for model in workspace.get("datasets") or []}
    actual_models = {row["model_id"] for row in tables["semantic_model"]}
    if expected_models != actual_models:
        failures.append(f"model identities {sorted(actual_models)} != {sorted(expected_models)}")

    users = []
    for item in payload(reader, "graph.users"):
        users.extend(item["payload"].get("value") or [])
    expected_users = {item["id"] for item in users}
    actual_users = {row["principal_id"] for row in tables["directory_principal"] if row["principal_type"] == "User"}
    if expected_users != actual_users:
        failures.append(f"user identities {actual_users} != {expected_users}")

    groups = []
    for item in payload(reader, "graph.groups"):
        groups.extend(item["payload"].get("value") or [])
    expected_groups = {item["id"] for item in groups}
    actual_groups = {row["principal_id"] for row in tables["directory_principal"] if row["principal_type"] == "Group"}
    if expected_groups != actual_groups:
        failures.append(f"group identities {actual_groups} != {expected_groups}")

    capacities = []
    for item in payload(reader, "powerbi.capacities"):
        capacities.extend(item["payload"].get("value") or [])
    expected_capacities = {item["id"] for item in capacities}
    actual_capacities = {row["capacity_id"] for row in tables["capacity"]}
    if expected_capacities != actual_capacities:
        failures.append("capacity identities differ")

    for workspace_id in expected_workspaces:
        expected_key = entity_key("kinfield-fictional", "workspace", workspace_id)
        if expected_key not in {row["workspace_key"] for row in tables["workspace"]}:
            failures.append(f"missing deterministic workspace key for {workspace_id}")

    names = {}
    for workspace in scanner["workspaces"]:
        for report in workspace.get("reports") or []:
            names.setdefault(report["name"], set()).add(report["id"])
    duplicates = {name: ids for name, ids in names.items() if len(ids) > 1}
    for name, ids in duplicates.items():
        keys = {row["report_key"] for row in tables["report"] if row["report_id"] in ids}
        if len(keys) != len(ids):
            failures.append(f"duplicate report name {name} collapsed identities")

    access_rows = []
    for item in payload(reader, "powerbi.workspace_access"):
        access_rows.extend([(item["observation"].get("resource_id"), user) for user in item["payload"].get("value") or []])
    if len(tables["workspace_role_assignment"]) < len(access_rows):
        failures.append("workspace role assignments fewer than independent access payload rows")

    if not tables["evidence_lineage"]:
        failures.append("missing provenance")
    if any(row["origin"] not in {"simulated_api", "supplementary"} for row in tables["evidence_lineage"]):
        failures.append("unexpected evidence origin")

    result = {"ok": not failures, "failures": failures, "independent_source": "BronzeEvidenceReader payloads"}
    print(json.dumps(result, indent=2))
    (project / "runtime" / "de06b-independent.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
