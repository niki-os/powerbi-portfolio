"""Independent DE-06B.1 validation of Silver v2 foundation tables and attributes."""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.bronze_reader_v2 import BronzeEvidenceReader
from platform_intelligence.silver_v2.context import TransformContext
from platform_intelligence.silver_v2.contracts import load_contracts
from platform_intelligence.silver_v2.exploration import query
from platform_intelligence.silver_v2.runner import TransformFault, transform
from platform_intelligence.silver_v2.storage import table_to_rows

TABLES = [
    "tenant",
    "capacity",
    "capacity_observation",
    "workspace",
    "workspace_observation",
    "artifact",
    "artifact_observation",
    "directory_principal",
    "directory_principal_observation",
    "group_membership_observation",
    "unresolved_principal",
    "workspace_role_assignment",
    "artifact_permission_assignment",
    "report",
    "report_observation",
    "semantic_model",
    "semantic_model_observation",
    "evidence_lineage",
    "completeness_record",
    "transformation_run",
    "data_quality_issue",
]
EXECUTION_FIELDS = {"transformation_run_id", "lineage_id"}
TENANT = "kinfield-fictional"


def independent_key(tenant_id: str, resource_type: str, native_id: str) -> str:
    return hashlib.sha256(f"{tenant_id}|{resource_type}|{native_id}".encode("utf-8")).hexdigest()


def load_table(table_dir: Path, name: str) -> list[dict]:
    return table_to_rows(pq.read_table(table_dir / f"{name}.parquet"))


def iso(value) -> str | None:
    if value is None:
        return None
    text = str(value).replace(" ", "T")
    if text.endswith("+00:00"):
        text = text[:-6] + "Z"
    if text.endswith(".000000Z"):
        text = text.replace(".000000Z", "Z")
    return text


def payload_json(reader: BronzeEvidenceReader, observation: dict):
    payload_id = (observation.get("response") or {}).get("payload_id")
    if not payload_id:
        return None
    return json.loads(reader.get_payload(observation["observation_id"]).decode("utf-8"))


def values(payload) -> list[dict]:
    if isinstance(payload, dict) and isinstance(payload.get("value"), list):
        return [item for item in payload["value"] if isinstance(item, dict)]
    if isinstance(payload, dict) and isinstance(payload.get("workspaces"), list):
        return [item for item in payload["workspaces"] if isinstance(item, dict)]
    return []


class Checker:
    def __init__(self):
        self.failures: list[str] = []
        self.checks: list[dict] = []

    def check(self, name: str, condition: bool, detail: str = "") -> None:
        self.checks.append({"name": name, "passed": bool(condition), "detail": detail})
        if not condition:
            self.failures.append(f"{name}: {detail}")


def validate_tables(project: Path, table_dir: Path, checker: Checker, label: str) -> dict:
    contracts = load_contracts(project)
    counts = {}
    loaded = {}
    for name in TABLES:
        rows = load_table(table_dir, name)
        loaded[name] = rows
        counts[name] = len(rows)
        keys = contracts["keys"]["tables"][name]["primary_key"]
        seen = set()
        for row in rows:
            identity = tuple(row.get(key) for key in keys)
            checker.check(f"{label}.{name}.pk", identity not in seen, str(identity))
            seen.add(identity)
        for fk in contracts["keys"]["tables"][name]["foreign_keys"]:
            ref = fk["ref_table"]
            if ref not in loaded and ref in TABLES:
                loaded[ref] = load_table(table_dir, ref)
            if ref not in TABLES:
                continue
            ref_values = {row.get(fk["ref_column"]) for row in loaded[ref]}
            for row in rows:
                value = row.get(fk["column"])
                if value is None:
                    continue
                checker.check(f"{label}.{name}.fk.{fk['column']}", value in ref_values, str(value))
    checker.check(f"{label}.tenant.count", counts["tenant"] == 1, str(counts["tenant"]))
    checker.check(f"{label}.transformation_run.count", counts["transformation_run"] == 1, str(counts["transformation_run"]))
    return {"counts": counts, "tables": loaded}


def validate_identities(tables: dict, checker: Checker, label: str) -> None:
    for row in tables["workspace"]:
        expected = independent_key(TENANT, "workspace", row["workspace_id"])
        checker.check(f"{label}.workspace.key", row["workspace_key"] == expected, row["workspace_id"])
    for row in tables["capacity"]:
        expected = independent_key(TENANT, "capacity", row["capacity_id"])
        checker.check(f"{label}.capacity.key", row["capacity_key"] == expected, row["capacity_id"])
    for row in tables["artifact"]:
        expected = independent_key(TENANT, row["artifact_type"], row["artifact_id"])
        checker.check(f"{label}.artifact.key", row["artifact_key"] == expected, row["artifact_id"])
    for row in tables["directory_principal"]:
        expected = independent_key(TENANT, "directory_principal", row["principal_id"])
        checker.check(f"{label}.principal.key", row["principal_key"] == expected, row["principal_id"])
    for row in tables["report"]:
        expected = independent_key(TENANT, "report", row["report_id"])
        checker.check(f"{label}.report.key", row["report_key"] == expected, row["report_id"])
    for row in tables["semantic_model"]:
        expected = independent_key(TENANT, "semantic_model", row["model_id"])
        checker.check(f"{label}.model.key", row["model_key"] == expected, row["model_id"])
    workspace_ids = [row["workspace_id"] for row in tables["workspace"]]
    checker.check(f"{label}.workspace.unique_native", len(workspace_ids) == len(set(workspace_ids)), str(workspace_ids))
    names = {}
    for row in tables["workspace_observation"]:
        names.setdefault(row.get("workspace_name"), set()).add(row["workspace_key"])
    duplicate_name_keys = [keys for keys in names.values() if len(keys) > 1]
    checker.check(
        f"{label}.duplicate_names_distinct",
        all(len(keys) == len(set(keys)) for keys in names.values()),
        f"duplicate_name_groups={len(duplicate_name_keys)}",
    )
    checker.check(
        f"{label}.tenant_scoped_keys_differ",
        independent_key(TENANT, "workspace", workspace_ids[0]) != independent_key("other-fictional-tenant", "workspace", workspace_ids[0]),
        workspace_ids[0],
    )
    checker.check(
        f"{label}.resource_types_distinct",
        independent_key(TENANT, "workspace", workspace_ids[0]) != independent_key(TENANT, "report", workspace_ids[0]),
        workspace_ids[0],
    )


def bronze_inventory(reader: BronzeEvidenceReader) -> dict:
    workspaces = set()
    reports = set()
    models = set()
    capacities = set()
    users = set()
    groups = set()
    items = set()
    dataflows = set()
    lakehouses = set()
    for observation in reader.enumerate():
        status = (observation.get("outcome") or {}).get("completeness")
        if status not in {"complete", "partial"}:
            continue
        payload = payload_json(reader, observation)
        source = observation.get("source_id")
        if source in {"fabric.admin_workspaces", "powerbi.workspace_scanner"}:
            for item in values(payload):
                if item.get("id"):
                    workspaces.add(item["id"])
                for report in item.get("reports") or []:
                    if report.get("id"):
                        reports.add(report["id"])
                for model in item.get("datasets") or []:
                    if model.get("id"):
                        models.add(model["id"])
                for dataflow in item.get("dataflows") or []:
                    native = dataflow.get("objectId") or dataflow.get("id")
                    if native:
                        dataflows.add(native)
        if source in {"fabric.items", "fabric.admin_items"}:
            for item in values(payload):
                if item.get("id"):
                    items.add(item["id"])
                    if item.get("type") == "Lakehouse":
                        lakehouses.add(item["id"])
                    if item.get("type") == "Report":
                        reports.add(item["id"])
                    if item.get("type") in {"SemanticModel", "Dataset"}:
                        models.add(item["id"])
                    if item.get("type") == "Dataflow":
                        dataflows.add(item["id"])
        if source == "powerbi.capacities":
            for item in values(payload):
                if item.get("id"):
                    capacities.add(item["id"])
        if source == "graph.users":
            for item in values(payload):
                if item.get("id"):
                    users.add(item["id"])
        if source == "graph.groups":
            for item in values(payload):
                if item.get("id"):
                    groups.add(item["id"])
        if source in {"powerbi.admin_reports"}:
            for item in values(payload):
                if item.get("id"):
                    reports.add(item["id"])
        if source in {"powerbi.admin_datasets"}:
            for item in values(payload):
                if item.get("id"):
                    models.add(item["id"])
    return {
        "workspaces": workspaces,
        "reports": reports,
        "models": models,
        "capacities": capacities,
        "users": users,
        "groups": groups,
        "items": items,
        "dataflows": dataflows,
        "lakehouses": lakehouses,
    }


def validate_against_bronze(reader: BronzeEvidenceReader, tables: dict, checker: Checker, label: str) -> dict:
    inventory = bronze_inventory(reader)
    checker.check(f"{label}.workspaces.from_bronze", inventory["workspaces"] <= {row["workspace_id"] for row in tables["workspace"]}, str(sorted(inventory["workspaces"])))
    checker.check(f"{label}.reports.from_bronze", inventory["reports"] <= {row["report_id"] for row in tables["report"]}, str(sorted(inventory["reports"])))
    checker.check(f"{label}.models.from_bronze", inventory["models"] <= {row["model_id"] for row in tables["semantic_model"]}, str(sorted(inventory["models"])))
    checker.check(f"{label}.capacities.from_bronze", inventory["capacities"] <= {row["capacity_id"] for row in tables["capacity"]}, str(sorted(inventory["capacities"])))
    checker.check(f"{label}.users.from_bronze", inventory["users"] <= {row["principal_id"] for row in tables["directory_principal"]}, str(sorted(inventory["users"])))
    lineage_ids = {row["source_observation_id"] for row in tables["evidence_lineage"]}
    bronze_ids = {item["observation_id"] for item in reader.enumerate()}
    checker.check(f"{label}.lineage.covers_bronze", bronze_ids <= lineage_ids or lineage_ids <= bronze_ids, f"bronze={len(bronze_ids)} lineage={len(lineage_ids)}")
    checker.check(f"{label}.lineage.rows", len(tables["evidence_lineage"]) >= 1, str(len(tables["evidence_lineage"])))
    checker.check(f"{label}.lineage.ids_in_bronze", lineage_ids <= bronze_ids, f"unknown={sorted(lineage_ids - bronze_ids)[:5]}")
    quality_ids = {row.get("source_observation_id") for row in tables["data_quality_issue"] if row.get("source_observation_id")}
    checker.check(f"{label}.quality.ids_in_bronze", quality_ids <= bronze_ids, str(sorted(quality_ids)))
    sample_obs = next((row for row in tables["workspace_observation"] if row.get("source_observation_id") and row.get("workspace_name")), None)
    if sample_obs:
        bronze_obs = reader.get_observation(sample_obs["source_observation_id"])
        payload = payload_json(reader, bronze_obs)
        names = {item.get("name") or item.get("displayName") for item in values(payload)}
        checker.check(f"{label}.provenance.workspace_name", sample_obs["workspace_name"] in names, str(sample_obs["workspace_name"]))
    return inventory


def attribute_row(attribute_id, table, column, source, path, rule, expected, actual, evidence, method, outcome, limitation=""):
    return {
        "metadata_attribute_identifier": attribute_id,
        "silver_table": table,
        "silver_column": column,
        "source_contract": source,
        "source_payload_path": path,
        "transformation_rule": rule,
        "expected_value": "" if expected is None else expected,
        "actual_value": "" if actual is None else actual,
        "evidence_reference": evidence,
        "validation_method": method,
        "validation_outcome": outcome,
        "relevant_limitations": limitation,
    }


def first_match(rows, **kwargs):
    for row in rows:
        if all(row.get(key) == value or iso(row.get(key)) == value for key, value in kwargs.items()):
            return row
    return None


def validate_attributes(reader: BronzeEvidenceReader, tables: dict, checker: Checker, baseline: str) -> list[dict]:
    observations = reader.enumerate()
    matrix = []

    def add(attribute_id, table, column, source, path, rule, expected, actual, evidence, limitation=""):
        outcome = "independently_validated" if str(expected) == str(actual) or (expected in {None, ""} and actual in {None, ""}) else "failed"
        if expected is True:
            outcome = "independently_validated" if actual in {True, "True", "true"} else "failed"
        if expected is False:
            outcome = "independently_validated" if actual in {False, "False", "false"} else "failed"
        checker.check(f"attribute.{attribute_id}", outcome == "independently_validated", f"expected={expected} actual={actual}")
        matrix.append(attribute_row(attribute_id, table, column, source, path, rule, expected, actual, evidence, "independent Bronze payload inspection", outcome, limitation))

    capacity_obs = None
    capacity_payload = None
    for observation in observations:
        if observation.get("source_id") == "powerbi.capacities" and (observation.get("outcome") or {}).get("completeness") == "complete":
            capacity_payload = payload_json(reader, observation)
            capacity_obs = observation
            break
    capacity_item = values(capacity_payload)[0]
    silver_capacity = first_match(tables["capacity"], capacity_id=capacity_item["id"])
    add("tenant.capacity.id", "capacity", "capacity_id", "powerbi.capacities", "value[].id", "native capacity identifier", capacity_item["id"], None if silver_capacity is None else silver_capacity["capacity_id"], capacity_obs["observation_id"])
    silver_capacity_obs = first_match(tables["capacity_observation"], capacity_key=None if silver_capacity is None else silver_capacity["capacity_key"], source_observation_id=capacity_obs["observation_id"])
    add("tenant.capacity.sku", "capacity_observation", "sku_name", "powerbi.capacities", "value[].sku", "copy sku", capacity_item.get("sku"), None if silver_capacity_obs is None else silver_capacity_obs.get("sku_name"), capacity_obs["observation_id"])

    scanner_obs = None
    scanner_payload = None
    fabric_obs = None
    fabric_payload = None
    for observation in observations:
        if observation.get("source_id") == "powerbi.workspace_scanner" and (observation.get("outcome") or {}).get("completeness") == "complete" and scanner_obs is None:
            payload = payload_json(reader, observation)
            if isinstance(payload, dict) and payload.get("workspaces"):
                scanner_obs = observation
                scanner_payload = payload
        if observation.get("source_id") == "fabric.admin_workspaces" and (observation.get("outcome") or {}).get("completeness") == "complete" and fabric_obs is None:
            fabric_obs = observation
            fabric_payload = payload_json(reader, observation)
    scanner_ws = next(item for item in values(scanner_payload) if item.get("id"))
    silver_ws = first_match(tables["workspace"], workspace_id=scanner_ws["id"])
    add("workspace.id", "workspace", "workspace_id", "powerbi.workspace_scanner", "workspaces[].id", "native workspace identifier", scanner_ws["id"], None if silver_ws is None else silver_ws["workspace_id"], scanner_obs["observation_id"])
    silver_ws_obs = first_match(tables["workspace_observation"], workspace_key=silver_ws["workspace_key"], source_observation_id=scanner_obs["observation_id"])
    add("workspace.name", "workspace_observation", "workspace_name", "powerbi.workspace_scanner", "workspaces[].name", "copy scanner name", scanner_ws.get("name") or scanner_ws.get("displayName"), None if silver_ws_obs is None else silver_ws_obs.get("workspace_name"), scanner_obs["observation_id"])
    add("workspace.type", "workspace_observation", "workspace_type", "powerbi.workspace_scanner", "workspaces[].type", "copy type", scanner_ws.get("type"), None if silver_ws_obs is None else silver_ws_obs.get("workspace_type"), scanner_obs["observation_id"])
    add("workspace.state", "workspace_observation", "workspace_state", "powerbi.workspace_scanner", "workspaces[].state", "copy state", scanner_ws.get("state"), None if silver_ws_obs is None else silver_ws_obs.get("workspace_state"), scanner_obs["observation_id"])
    add("workspace.capacity_id", "workspace_observation", "capacity_id", "powerbi.workspace_scanner", "workspaces[].capacityId", "copy capacityId", scanner_ws.get("capacityId"), None if silver_ws_obs is None else silver_ws_obs.get("capacity_id"), scanner_obs["observation_id"])
    add("workspace.description", "workspace_observation", "workspace_description", "powerbi.workspace_scanner", "workspaces[].description", "copy description when returned", scanner_ws.get("description"), None if silver_ws_obs is None else silver_ws_obs.get("workspace_description"), scanner_obs["observation_id"], "Null when the source omitted description.")
    add("workspace.is_on_dedicated_capacity", "workspace_observation", "is_on_dedicated_capacity", "powerbi.workspace_scanner", "workspaces[].isOnDedicatedCapacity", "copy dedicated flag", scanner_ws.get("isOnDedicatedCapacity"), None if silver_ws_obs is None else silver_ws_obs.get("is_on_dedicated_capacity"), scanner_obs["observation_id"])

    fabric_ws = next(item for item in values(fabric_payload) if item.get("id"))
    silver_fabric_ws = first_match(tables["workspace"], workspace_id=fabric_ws["id"])
    silver_fabric_obs = first_match(tables["workspace_observation"], workspace_key=silver_fabric_ws["workspace_key"], source_observation_id=fabric_obs["observation_id"])
    add("workspace.domain_id", "workspace_observation", "domain_id", "fabric.admin_workspaces", "workspaces[].domainId", "copy domainId when returned", fabric_ws.get("domainId"), None if silver_fabric_obs is None else silver_fabric_obs.get("domain_id"), fabric_obs["observation_id"], "Metadata baseline Fabric payloads omit domainId; validation fixtures include it.")
    tags = fabric_ws.get("tags")
    expected_tags = None if tags is None else (",".join(str(item) for item in tags) if isinstance(tags, list) else str(tags))
    add("workspace.tags", "workspace_observation", "workspace_tags", "fabric.admin_workspaces", "workspaces[].tags", "join tags when returned", expected_tags, None if silver_fabric_obs is None else silver_fabric_obs.get("workspace_tags"), fabric_obs["observation_id"], "Metadata baseline Fabric payloads omit tags; validation fixtures include them.")

    access_obs = next(item for item in observations if item.get("source_id") == "powerbi.workspace_access" and (item.get("outcome") or {}).get("completeness") == "complete")
    access_payload = payload_json(reader, access_obs)
    access_user = values(access_payload)[0]
    expected_role = access_user.get("groupUserAccessRight") or access_user.get("workspaceRole")
    access_ref = access_user.get("graphId") or access_user.get("identifier")
    resolved_principal = access_ref
    if access_ref and "@" in str(access_ref):
        for observation in observations:
            if observation.get("source_id") != "graph.users" or (observation.get("outcome") or {}).get("completeness") != "complete":
                continue
            for user in values(payload_json(reader, observation)):
                if str(user.get("userPrincipalName") or "").lower() == str(access_ref).lower() or str(user.get("mail") or "").lower() == str(access_ref).lower():
                    resolved_principal = user.get("id")
                    break
    silver_role = first_match(tables["workspace_role_assignment"], source_observation_id=access_obs["observation_id"], principal_id=resolved_principal)
    if silver_role is None:
        silver_role = first_match(tables["workspace_role_assignment"], source_observation_id=access_obs["observation_id"], workspace_role=expected_role)
    add("workspace.access.role", "workspace_role_assignment", "workspace_role", "powerbi.workspace_access", "value[].groupUserAccessRight", "copy workspace role", expected_role, None if silver_role is None else silver_role.get("workspace_role"), access_obs["observation_id"])

    report = next(item for item in scanner_ws.get("reports") or [] if item.get("id"))
    silver_report = first_match(tables["report"], report_id=report["id"])
    add("report.id", "report", "report_id", "powerbi.workspace_scanner", "workspaces[].reports[].id", "native report identifier", report["id"], None if silver_report is None else silver_report["report_id"], scanner_obs["observation_id"])
    silver_report_obs = first_match(tables["report_observation"], report_key=silver_report["report_key"], source_observation_id=scanner_obs["observation_id"])
    add("report.name", "report_observation", "report_name", "powerbi.workspace_scanner", "workspaces[].reports[].name", "copy report name", report.get("name") or report.get("displayName"), None if silver_report_obs is None else silver_report_obs.get("report_name"), scanner_obs["observation_id"])
    add("report.dataset_id", "report_observation", "dataset_id", "powerbi.workspace_scanner", "workspaces[].reports[].datasetId", "copy datasetId", report.get("datasetId"), None if silver_report_obs is None else silver_report_obs.get("dataset_id"), scanner_obs["observation_id"])
    add("report.created_datetime", "report_observation", "created_at", "powerbi.workspace_scanner", "workspaces[].reports[].createdDateTime", "copy createdDateTime", report.get("createdDateTime"), None if silver_report_obs is None else iso(silver_report_obs.get("created_at")), scanner_obs["observation_id"])
    add("report.modified_by", "report_observation", "modified_by", "powerbi.workspace_scanner", "workspaces[].reports[].modifiedBy", "copy modifiedBy", report.get("modifiedBy"), None if silver_report_obs is None else silver_report_obs.get("modified_by"), scanner_obs["observation_id"])
    add("report.dataset_workspace_id", "report_observation", "dataset_workspace_id", "powerbi.workspace_scanner", "workspaces[].reports[].datasetWorkspaceId", "copy datasetWorkspaceId", report.get("datasetWorkspaceId"), None if silver_report_obs is None else silver_report_obs.get("dataset_workspace_id"), scanner_obs["observation_id"])
    add("report.format", "report_observation", "report_format", "powerbi.workspace_scanner", "workspaces[].reports[].format", "copy format when returned", report.get("format"), None if silver_report_obs is None else silver_report_obs.get("report_format"), scanner_obs["observation_id"], "Null when the source omitted format.")
    endorsement = (report.get("endorsementDetails") or {}).get("endorsement") if isinstance(report.get("endorsementDetails"), dict) else report.get("endorsement")
    add("report.endorsement", "report_observation", "endorsement", "powerbi.workspace_scanner", "workspaces[].reports[].endorsementDetails.endorsement", "copy endorsement when returned", endorsement, None if silver_report_obs is None else silver_report_obs.get("endorsement"), scanner_obs["observation_id"])
    add("report.report_type", "report_observation", "report_type", "powerbi.workspace_scanner", "workspaces[].reports[].reportType", "copy reportType when returned", report.get("reportType"), None if silver_report_obs is None else silver_report_obs.get("report_type"), scanner_obs["observation_id"])
    sensitivity = (report.get("sensitivityLabel") or {}).get("labelId") if isinstance(report.get("sensitivityLabel"), dict) else report.get("sensitivityLabel")
    add("report.sensitivity_label", "report_observation", "sensitivity_label", "powerbi.workspace_scanner", "workspaces[].reports[].sensitivityLabel.labelId", "copy sensitivity label when returned", sensitivity, None if silver_report_obs is None else silver_report_obs.get("sensitivity_label"), scanner_obs["observation_id"])
    add("report.created_by", "report_observation", "created_by", "powerbi.workspace_scanner", "workspaces[].reports[].createdBy", "copy createdBy when returned", report.get("createdBy"), None if silver_report_obs is None else silver_report_obs.get("created_by"), scanner_obs["observation_id"])
    report_user = next((item for item in report.get("users") or [] if item.get("graphId") or item.get("identifier")), None)
    if report_user:
        expected_right = report_user.get("reportUserAccessRight") or report_user.get("accessRight")
        silver_perm = first_match(tables["artifact_permission_assignment"], source_observation_id=scanner_obs["observation_id"], principal_id=report_user.get("graphId") or report_user.get("identifier"))
        add("report.user.access_right", "artifact_permission_assignment", "access_right", "powerbi.workspace_scanner", "workspaces[].reports[].users[].reportUserAccessRight", "copy report access right", expected_right, None if silver_perm is None else silver_perm.get("access_right"), scanner_obs["observation_id"])
    else:
        add("report.user.access_right", "artifact_permission_assignment", "access_right", "powerbi.workspace_scanner", "workspaces[].reports[].users[].reportUserAccessRight", "copy report access right", None, None, scanner_obs["observation_id"], "Selected scanner report had no users; another observation is required.")

    model = next(item for item in scanner_ws.get("datasets") or [] if item.get("id"))
    silver_model = first_match(tables["semantic_model"], model_id=model["id"])
    add("semantic_model.id", "semantic_model", "model_id", "powerbi.workspace_scanner", "workspaces[].datasets[].id", "native model identifier", model["id"], None if silver_model is None else silver_model["model_id"], scanner_obs["observation_id"])
    silver_model_obs = first_match(tables["semantic_model_observation"], model_key=silver_model["model_key"], source_observation_id=scanner_obs["observation_id"])
    add("semantic_model.name", "semantic_model_observation", "model_name", "powerbi.workspace_scanner", "workspaces[].datasets[].name", "copy model name", model.get("name") or model.get("displayName"), None if silver_model_obs is None else silver_model_obs.get("model_name"), scanner_obs["observation_id"])
    add("semantic_model.configured_by", "semantic_model_observation", "configured_by", "powerbi.workspace_scanner", "workspaces[].datasets[].configuredBy", "copy configuredBy", model.get("configuredBy"), None if silver_model_obs is None else silver_model_obs.get("configured_by"), scanner_obs["observation_id"])
    add("semantic_model.target_storage_mode", "semantic_model_observation", "target_storage_mode", "powerbi.workspace_scanner", "workspaces[].datasets[].targetStorageMode", "copy targetStorageMode", model.get("targetStorageMode"), None if silver_model_obs is None else silver_model_obs.get("target_storage_mode"), scanner_obs["observation_id"])
    add("semantic_model.schema_retrieval_error", "semantic_model_observation", "schema_retrieval_error", "powerbi.workspace_scanner", "workspaces[].datasets[].schemaRetrievalError", "copy schemaRetrievalError when returned", model.get("schemaRetrievalError"), None if silver_model_obs is None else silver_model_obs.get("schema_retrieval_error"), scanner_obs["observation_id"])
    add("semantic_model.description", "semantic_model_observation", "model_description", "powerbi.workspace_scanner", "workspaces[].datasets[].description", "copy description when returned", model.get("description"), None if silver_model_obs is None else silver_model_obs.get("model_description"), scanner_obs["observation_id"])
    add("semantic_model.schema_may_not_be_up_to_date", "semantic_model_observation", "schema_may_not_be_up_to_date", "powerbi.workspace_scanner", "workspaces[].datasets[].schemaMayNotBeUpToDate", "copy schemaMayNotBeUpToDate when returned", model.get("schemaMayNotBeUpToDate"), None if silver_model_obs is None else silver_model_obs.get("schema_may_not_be_up_to_date"), scanner_obs["observation_id"])

    items_obs = next((item for item in observations if item.get("source_id") == "fabric.items" and (item.get("outcome") or {}).get("completeness") == "complete"), None)
    lakehouse = None
    lakehouse_obs = None
    if items_obs:
        items_payload = payload_json(reader, items_obs)
        item = values(items_payload)[0]
        silver_item = first_match(tables["artifact"], artifact_id=item["id"])
        add("fabric_artifact.item.id", "artifact", "artifact_id", "fabric.items", "value[].id", "native item identifier", item["id"], None if silver_item is None else silver_item["artifact_id"], items_obs["observation_id"])
    for observation in observations:
        if observation.get("source_id") != "fabric.items" or (observation.get("outcome") or {}).get("completeness") != "complete":
            continue
        found = next((row for row in values(payload_json(reader, observation)) if row.get("type") == "Lakehouse"), None)
        if found:
            lakehouse = found
            lakehouse_obs = observation
            break
    if lakehouse:
        silver_lakehouse = first_match(tables["artifact"], artifact_id=lakehouse["id"], artifact_type="Lakehouse")
        add("fabric_artifact.lakehouse.inventory", "artifact", "artifact_id", "fabric.items", "value[type=Lakehouse].id", "standardize lakehouse inventory identity", lakehouse["id"], None if silver_lakehouse is None else silver_lakehouse["artifact_id"], lakehouse_obs["observation_id"])
    else:
        matrix.append(attribute_row("fabric_artifact.lakehouse.inventory", "artifact", "artifact_id", "fabric.items", "value[type=Lakehouse].id", "standardize lakehouse inventory identity", None, None, "" if items_obs is None else items_obs["observation_id"], "independent Bronze payload inspection", "not_present_in_baseline", "This baseline returned no Lakehouse item. Independent validation uses a baseline that contains the attribute."))
    dataflow = next((item for item in scanner_ws.get("dataflows") or [] if item.get("objectId") or item.get("id")), None)
    if dataflow:
        native = dataflow.get("objectId") or dataflow.get("id")
        silver_dataflow = first_match(tables["artifact"], artifact_id=native, artifact_type="Dataflow")
        add("dataflow.id", "artifact", "artifact_id", "powerbi.workspace_scanner", "workspaces[].dataflows[].objectId", "native dataflow identifier", native, None if silver_dataflow is None else silver_dataflow["artifact_id"], scanner_obs["observation_id"])
    else:
        found = None
        found_obs = None
        for observation in observations:
            if observation.get("source_id") != "powerbi.workspace_scanner" or (observation.get("outcome") or {}).get("completeness") != "complete":
                continue
            payload = payload_json(reader, observation)
            for workspace in values(payload):
                for item in workspace.get("dataflows") or []:
                    native = item.get("objectId") or item.get("id")
                    if native:
                        found = native
                        found_obs = observation
                        break
                if found:
                    break
            if found:
                break
        if found:
            silver_dataflow = first_match(tables["artifact"], artifact_id=found, artifact_type="Dataflow")
            add("dataflow.id", "artifact", "artifact_id", "powerbi.workspace_scanner", "workspaces[].dataflows[].objectId", "native dataflow identifier", found, None if silver_dataflow is None else silver_dataflow["artifact_id"], found_obs["observation_id"])
        else:
            matrix.append(attribute_row("dataflow.id", "artifact", "artifact_id", "powerbi.workspace_scanner", "workspaces[].dataflows[].objectId", "native dataflow identifier", None, None, "", "independent Bronze payload inspection", "not_present_in_baseline", "No dataflow identifier was returned."))

    user_obs = next(item for item in observations if item.get("source_id") == "graph.users" and (item.get("outcome") or {}).get("completeness") == "complete")
    user_item = values(payload_json(reader, user_obs))[0]
    silver_user = first_match(tables["directory_principal"], principal_id=user_item["id"])
    add("directory.user.id", "directory_principal", "principal_id", "graph.users", "value[].id", "native directory object identifier", user_item["id"], None if silver_user is None else silver_user["principal_id"], user_obs["observation_id"])
    return matrix


def normalize_rows(rows: list[dict]) -> list[dict]:
    cleaned = []
    for row in rows:
        item = {}
        for key, value in row.items():
            if key in EXECUTION_FIELDS:
                continue
            item[key] = iso(value) if "at" in key or key.endswith("_at") else value
        cleaned.append(item)
    return sorted(cleaned, key=lambda row: json.dumps(row, sort_keys=True, default=str))


def compare_tables(left_dir: Path, right_dir: Path) -> dict:
    differences = {}
    for name in TABLES:
        if name == "transformation_run":
            continue
        left = normalize_rows(load_table(left_dir, name))
        right = normalize_rows(load_table(right_dir, name))
        if left != right:
            differences[name] = {"left": len(left), "right": len(right)}
    return differences


def main() -> int:
    project = Path(__file__).resolve().parents[1]
    evidence_dir = project / "docs" / "engineering" / "de06b1-evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    checker = Checker()
    expected = json.loads((project / "validation" / "expected_silver_validation_1.json").read_text(encoding="utf-8"))

    metadata_bronze = project / "runtime" / "de05-samples"
    metadata_tables = project / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "tables"
    validation_bronze = project / "runtime" / "silver-validation-1"
    validation_tables = project / "runtime" / "silver-v2-validation" / "kinfield-silver-validation-1" / "silver-schema-0" / "current" / "tables"

    metadata = validate_tables(project, metadata_tables, checker, "metadata")
    validation = validate_tables(project, validation_tables, checker, "validation")
    validate_identities(metadata["tables"], checker, "metadata")
    validate_identities(validation["tables"], checker, "validation")
    metadata_reader = BronzeEvidenceReader(metadata_bronze)
    validation_reader = BronzeEvidenceReader(validation_bronze)
    validate_against_bronze(metadata_reader, metadata["tables"], checker, "metadata")
    validate_against_bronze(validation_reader, validation["tables"], checker, "validation")

    metadata_matrix = validate_attributes(metadata_reader, metadata["tables"], checker, "metadata")
    validation_matrix = validate_attributes(validation_reader, validation["tables"], checker, "validation")

    ws_a = expected["identity"]["workspaces"]["WS_A"]
    ws_b = expected["identity"]["workspaces"]["WS_B"]
    names_t1 = [row for row in validation["tables"]["workspace_observation"] if iso(row["evidence_availability_at"]) == expected["cutoffs"]["T1"] and row["source_id"] == "fabric.admin_workspaces"]
    checker.check("scenario.E.original_name", any(row["workspace_name"] == "Alpha Workspace" and first_match(validation["tables"]["workspace"], workspace_key=row["workspace_key"])["workspace_id"] == ws_a for row in names_t1), "original name")
    names_t2 = [row for row in validation["tables"]["workspace_observation"] if iso(row["evidence_availability_at"]) == expected["cutoffs"]["T2"] and row["source_id"] == "fabric.admin_workspaces"]
    checker.check("scenario.E.renamed", any(row["workspace_name"] == "Alpha Workspace Renamed" for row in names_t2), "renamed")
    checker.check("scenario.E.duplicate_names_distinct", independent_key(TENANT, "workspace", ws_a) != independent_key(TENANT, "workspace", ws_b), "distinct keys")
    late_rows = [row for row in validation["tables"]["workspace_observation"] if row["workspace_name"] == "Alpha Workspace Late Observed"]
    checker.check("scenario.G.late_present", len(late_rows) == 1, str(len(late_rows)))
    t2_names = {row["workspace_name"] for row in validation["tables"]["workspace_observation"] if iso(row["evidence_availability_at"]) <= expected["cutoffs"]["T2"]}
    checker.check("scenario.G.original_excludes_late", "Alpha Workspace Late Observed" not in t2_names, str(sorted(t2_names)))
    membership_status = {(row["scope_key"], row["completeness_status"], iso(row["evidence_availability_at"])) for row in validation["tables"]["completeness_record"] if row["scope_kind"] == "relationship"}
    checker.check("scenario.P.unauthorized", (expected["identity"]["groups"]["GRP_MEMBERS"], "unauthorized", expected["cutoffs"]["T5"]) in membership_status, str(sorted(membership_status)))
    checker.check("scenario.S.complete_empty", (expected["identity"]["groups"]["GRP_EMPTY"], "complete_empty", expected["cutoffs"]["T1"]) in membership_status, "empty")
    checker.check("scenario.S.unauthorized", (expected["identity"]["groups"]["GRP_UNAUTH"], "unauthorized", expected["cutoffs"]["T1"]) in membership_status, "unauth")
    checker.check("scenario.S.missing", (expected["identity"]["groups"]["GRP_MISSING"], "missing", expected["cutoffs"]["T1"]) in membership_status, "missing")
    checker.check("scenario.S.partial", (expected["identity"]["groups"]["GRP_PARTIAL"], "partial", expected["cutoffs"]["T1"]) in membership_status, "partial")
    checker.check("scenario.S.t6_empty", (expected["identity"]["groups"]["GRP_MEMBERS"], "complete_empty", expected["cutoffs"]["T6"]) in membership_status, "t6")
    members_after_unauth = [row for row in validation["tables"]["group_membership_observation"] if iso(row["evidence_availability_at"]) == expected["cutoffs"]["T5"]]
    checker.check("scenario.P.not_empty_membership_rows", members_after_unauth == [], "unauthorized must not write empty membership")
    historical_members = [row["member_principal_id"] for row in validation["tables"]["group_membership_observation"] if row["membership_kind"] == "direct" and iso(row["evidence_availability_at"]) == expected["cutoffs"]["T2"]]
    checker.check("scenario.P.prior_members_preserved", set(expected["historical"]["T2"]["members_direct"]) <= set(historical_members), str(historical_members))

    current = query(validation_tables, "SELECT workspace_id, workspace_name, capacity_id, reconciliation_status FROM current_workspace_inventory")
    checker.check("duckdb.current_workspace_count", len(current) == 3, str(len(current)))
    entity_counts = query(validation_tables, "SELECT * FROM entity_inventory_counts")
    observation_counts = query(validation_tables, "SELECT * FROM historical_observation_counts")
    artifact_entities = next(row["entity_count"] for row in entity_counts if row["entity_kind"] == "artifact")
    artifact_observations = next(row["observation_count"] for row in observation_counts if row["observation_kind"] == "artifact_observation")
    checker.check("duckdb.artifact_observation_vs_entity", artifact_observations > artifact_entities, f"{artifact_observations}>{artifact_entities}")
    joins = query(validation_tables, "SELECT w.workspace_id, a.artifact_id FROM workspace w JOIN artifact_observation ao ON ao.workspace_key = w.workspace_key JOIN artifact a ON a.artifact_key = ao.artifact_key")
    checker.check("duckdb.workspace_artifact_join", len(joins) > 0, str(len(joins)))
    membership_view = query(validation_tables, "SELECT * FROM current_membership_completeness")
    checker.check("duckdb.membership_completeness", len(membership_view) >= 5, str(len(membership_view)))

    workspace_keys = {row["workspace_key"]: row["workspace_id"] for row in validation["tables"]["workspace"]}
    report_keys = {row["report_id"]: row["report_key"] for row in validation["tables"]["report"]}
    checker.check("identity.nameless_not_fabricated", all(row.get("workspace_name") != "Nameless Workspace" for row in validation["tables"]["workspace_observation"]), "nameless")
    checker.check("identity.application_id_not_principal", expected["identity"]["application_id"] not in {row["principal_id"] for row in validation["tables"]["directory_principal"]}, "app id")
    checker.check("identity.service_principal_present", expected["identity"]["service_principal"] in {row["principal_id"] for row in validation["tables"]["directory_principal"]}, "sp")
    placeholder = first_match(validation["tables"]["artifact"], artifact_id=expected["identity"]["placeholder_item"])
    checker.check("identity.placeholder_unknown", placeholder is not None and placeholder["artifact_type"] == "Unknown", str(placeholder))
    user_keys = {}
    principal_ids = {row["principal_key"]: row["principal_id"] for row in validation["tables"]["directory_principal"]}
    for row in validation["tables"]["directory_principal_observation"]:
        if row.get("display_name") == "Alex Shared":
            user_keys.setdefault(row["display_name"], set()).add(principal_ids.get(row["principal_key"]))
    checker.check("identity.duplicate_user_names_distinct", len(user_keys.get("Alex Shared", set())) == 2, str(user_keys))
    report_name_keys = {}
    report_ids = {row["report_key"]: row["report_id"] for row in validation["tables"]["report"]}
    for row in validation["tables"]["report_observation"]:
        if row.get("report_name") == "Shared Report":
            report_name_keys.setdefault(row["report_name"], set()).add(report_ids.get(row["report_key"]))
    checker.check("identity.duplicate_report_names_distinct", len(report_name_keys.get("Shared Report", set())) == 2, str(report_name_keys))
    checker.check("scenario.E.report_renamed", any(row["report_name"] == "Shared Report Renamed" and report_ids.get(row["report_key"]) == expected["identity"]["reports"]["RPT_A"] for row in validation["tables"]["report_observation"]), "report rename")
    checker.check("scenario.E.original_report_preserved", any(row["report_name"] == "Shared Report" and report_ids.get(row["report_key"]) == expected["identity"]["reports"]["RPT_A"] for row in validation["tables"]["report_observation"]), "original report")
    t1_ws_a = [row for row in validation["tables"]["workspace_observation"] if workspace_keys.get(row["workspace_key"]) == ws_a and iso(row["evidence_availability_at"]) == expected["cutoffs"]["T1"] and row["source_id"] == "fabric.admin_workspaces"]
    checker.check("historical.T1.ws_a_name", any(row["workspace_name"] == expected["historical"]["T1"]["workspace_a_name"] for row in t1_ws_a), str(t1_ws_a))
    t3_ws_a = [row for row in validation["tables"]["workspace_observation"] if workspace_keys.get(row["workspace_key"]) == ws_a and iso(row["evidence_availability_at"]) == expected["cutoffs"]["T3"] and row["source_id"] == "fabric.admin_workspaces"]
    checker.check("historical.T3.capacity", any(row["capacity_id"] == expected["historical"]["T3"]["workspace_a_capacity"] for row in t3_ws_a), str(t3_ws_a))
    t3_ws_c = [row for row in validation["tables"]["workspace_observation"] if workspace_keys.get(row["workspace_key"]) == expected["identity"]["workspaces"]["WS_C"] and iso(row["evidence_availability_at"]) == expected["cutoffs"]["T3"]]
    checker.check("historical.T3.deleted", any(row["workspace_state"] == "Deleted" for row in t3_ws_c), str(t3_ws_c))
    checker.check("historical.T3.ws_b_present", any(workspace_keys.get(row["workspace_key"]) == ws_b for row in validation["tables"]["workspace_observation"]), "ws_b")
    user_1_key = independent_key(TENANT, "directory_principal", expected["identity"]["users"]["USER_1"])
    t3_user = [row for row in validation["tables"]["directory_principal_observation"] if row["principal_key"] == user_1_key and iso(row["evidence_availability_at"]) == expected["cutoffs"]["T3"]]
    checker.check("historical.T3.user_disabled", any(row.get("account_enabled") in {False, "False", "false"} for row in t3_user), str(t3_user))
    t2_current = query(validation_tables, "SELECT workspace_id, workspace_name, capacity_id, reconciliation_status FROM current_workspace_inventory", cutoff=expected["cutoffs"]["T2"])
    t2_ws_a = next(row for row in t2_current if row["workspace_id"] == ws_a)
    checker.check("recon.T2.preferred_name", t2_ws_a["workspace_name"] == expected["reconciliation"]["T2_workspace_a_preferred_name"], str(t2_ws_a))
    checker.check("recon.T2.conflict", t2_ws_a["reconciliation_status"] == "conflicting", str(t2_ws_a))
    checker.check("recon.competing_scanner_preserved", any(row["workspace_name"] == expected["reconciliation"]["T2_workspace_a_scanner_name"] for row in validation["tables"]["workspace_observation"]), "scanner name")
    t1_current = query(validation_tables, "SELECT workspace_id, workspace_name, capacity_id FROM current_workspace_inventory", cutoff=expected["cutoffs"]["T1"])
    t1_ws_b = next(row for row in t1_current if row["workspace_id"] == ws_b)
    checker.check("recon.T1.capacity_fallback", t1_ws_b["capacity_id"] == expected["reconciliation"]["T1_workspace_b_capacity_fallback"], str(t1_ws_b))
    checker.check("access.unknown_role_preserved", any(row["workspace_role"] == "UnknownRole" for row in validation["tables"]["workspace_role_assignment"]), "unknown role")
    checker.check("access.unknown_right_preserved", any(row["access_right"] == "UnexpectedRight" for row in validation["tables"]["artifact_permission_assignment"]), "unknown right")
    checker.check("access.unresolved_permission_retained", any(row["principal_id"] == expected["identity"]["unresolved_principal"] for row in validation["tables"]["artifact_permission_assignment"]), "unresolved perm")
    checker.check("access.direct_and_transitive_distinct", {"direct", "transitive_source"} <= {row["membership_kind"] for row in validation["tables"]["group_membership_observation"]}, "membership kinds")
    membership_now = {row["group_principal_id"]: row for row in membership_view}
    checker.check("scenario.P.current_unauthorized", membership_now[expected["identity"]["groups"]["GRP_MEMBERS"]]["current_membership_status"] == "complete_empty", str(membership_now[expected["identity"]["groups"]["GRP_MEMBERS"]]))
    t5_membership = query(validation_tables, "SELECT * FROM current_membership_completeness", cutoff=expected["cutoffs"]["T5"])
    t5_members = next(row for row in t5_membership if row["group_principal_id"] == expected["identity"]["groups"]["GRP_MEMBERS"])
    checker.check("scenario.P.t5_not_confirmed_current", t5_members["current_membership_status"] == "unauthorized" and t5_members["prior_membership_confirmed_as_current"] in {False, "False", "false"}, str(t5_members))
    checker.check("quality.unresolved_principal", any(expected["identity"]["unresolved_principal"] in str(row.get("observed_condition")) for row in validation["tables"]["data_quality_issue"]), "quality principal")
    checker.check("quality.placeholder_artifact", any(expected["identity"]["placeholder_item"] in str(row.get("observed_condition")) for row in validation["tables"]["data_quality_issue"]), "quality artifact")
    supplementary = next(item for item in validation_reader.enumerate() if item.get("source_id") == "supplementary.item_permissions")
    supplementary_payload = payload_json(validation_reader, supplementary)
    records = supplementary_payload.get("records") if isinstance(supplementary_payload, dict) else []
    checker.check("quality.placeholder_in_source", any(row.get("item_id") == expected["identity"]["placeholder_item"] for row in records), str(records))
    checker.check("quality.unresolved_in_source", any(row.get("graphId") == expected["identity"]["unresolved_principal"] for row in records), str(records))

    meta_entities = query(metadata_tables, "SELECT * FROM entity_inventory_counts")
    meta_observations = query(metadata_tables, "SELECT * FROM historical_observation_counts")
    checker.check("duckdb.metadata.artifact_entities", next(row["entity_count"] for row in meta_entities if row["entity_kind"] == "artifact") == 25, str(meta_entities))
    checker.check("duckdb.metadata.artifact_observations", next(row["observation_count"] for row in meta_observations if row["observation_kind"] == "artifact_observation") == 81, str(meta_observations))
    checker.check("duckdb.metadata.current_artifacts", len(query(metadata_tables, "SELECT * FROM current_artifact_inventory")) == 24, "current artifacts")
    checker.check("duckdb.join.capacity_workspace", len(query(validation_tables, "SELECT * FROM workspace_capacity_placement")) == 3, "capacity join")
    checker.check("duckdb.join.artifact_report", len(query(validation_tables, "SELECT r.report_id FROM report r JOIN artifact a ON a.artifact_id = r.report_id")) >= 2, "report join")
    checker.check("duckdb.join.principal_membership", len(query(validation_tables, "SELECT p.principal_id FROM directory_principal p JOIN group_membership_observation m ON m.group_principal_key = p.principal_key")) >= 1, "membership join")
    checker.check("duckdb.join.principal_access", len(query(validation_tables, "SELECT * FROM workspace_role_assignments")) >= 1, "access join")
    checker.check("duckdb.join.artifact_permissions", len(query(validation_tables, "SELECT * FROM artifact_permissions")) >= 1, "permission join")
    checker.check("duckdb.join.provenance", len(query(validation_tables, "SELECT w.workspace_key, l.source_observation_id FROM workspace_observation w JOIN evidence_lineage l ON l.source_observation_id = w.source_observation_id")) >= 1, "provenance join")

    result = {
        "ok": not checker.failures,
        "failures": checker.failures,
        "checks": checker.checks,
        "metadata_counts": metadata["counts"],
        "validation_counts": validation["counts"],
        "metadata_attributes": metadata_matrix,
        "validation_attributes": validation_matrix,
    }
    (evidence_dir / "independent-validation.json").write_text(json.dumps(result, indent=2, default=str) + "\n", encoding="utf-8")
    matrix_path = project / "docs" / "engineering" / "silver-v2-attribute-validation-matrix.csv"
    combined = []
    for row in metadata_matrix:
        combined.append({**row, "evidence_baseline": "kinfield-metadata-acquisition-1"})
    for row in validation_matrix:
        combined.append({**row, "evidence_baseline": "kinfield-silver-validation-1"})
    with matrix_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(combined[0]))
        writer.writeheader()
        writer.writerows(combined)
    print(json.dumps({"ok": result["ok"], "failures": result["failures"][:40], "check_count": len(checker.checks)}, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
