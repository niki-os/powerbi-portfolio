"""Normalize trusted Bronze extracts into Silver tables."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from platform_intelligence.bronze_reader import BronzeExtract, discover_bronze, read_json, trusted_extracts

GROUP_RE = re.compile(r"/groups/([0-9a-fA-F-]{36})")
DATASET_RE = re.compile(r"/datasets/([0-9a-fA-F-]{36})/")
USER_RE = re.compile(r"/users/([0-9a-fA-F-]{36})/")


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        pq.write_table(pa.table({"_empty": pa.array([], type=pa.bool_())}), path)
        return
    columns = sorted({key for row in rows for key in row})
    arrays = []
    for column in columns:
        values = [row.get(column) for row in rows]
        arrays.append(pa.array(values))
    pq.write_table(pa.Table.from_arrays(arrays, names=columns), path)


def _day(value: str | None) -> str | None:
    if not value:
        return None
    return value[:10]


def _payloads(extract: BronzeExtract) -> list:
    loaded = []
    for path in extract.payloads:
        if path.suffix == ".json" and not path.name.endswith(".meta.json"):
            loaded.append(read_json(path))
    return loaded


def _supplementary_records(extract: BronzeExtract) -> tuple[list[dict], dict | None]:
    for payload in _payloads(extract):
        if isinstance(payload, dict) and "records" in payload:
            return list(payload["records"]), None
        if isinstance(payload, dict) and "document" in payload:
            return [], payload["document"]
    return [], None


def build_silver(runtime_root: Path, output_dir: Path) -> dict:
    extracts = discover_bronze(runtime_root)
    trusted = trusted_extracts(extracts)
    silver = output_dir / "silver"
    silver.mkdir(parents=True, exist_ok=True)

    workspaces: list[dict] = []
    reports: list[dict] = []
    models: list[dict] = []
    fabric_workspaces: list[dict] = []
    fabric_items: list[dict] = []
    capacities: list[dict] = []
    gateways: list[dict] = []
    users: list[dict] = []
    licenses: list[dict] = []
    access: list[dict] = []
    activity_raw: list[dict] = []
    refreshes_raw: list[dict] = []
    coverage_days: set[str] = set()
    refresh_extracts: list[dict] = []
    access_extracts: list[dict] = []
    license_users: set[tuple[str, str]] = set()

    for extract in trusted:
        observed = _day(extract.observation_at) or extract.observation_end
        if extract.source_id == "powerbi.workspace_scanner":
            for payload in _payloads(extract):
                if not isinstance(payload, dict) or "workspaces" not in payload:
                    continue
                for workspace in payload["workspaces"]:
                    workspaces.append(
                        {
                            "snapshot_date": observed,
                            "workspace_id": workspace.get("id"),
                            "workspace_name": workspace.get("name"),
                            "workspace_type": workspace.get("type"),
                            "state": workspace.get("state"),
                            "capacity_id": workspace.get("capacityId"),
                            "run_id": extract.run_id,
                        }
                    )
                    for report in workspace.get("reports") or []:
                        endorsement = None
                        details = report.get("endorsementDetails")
                        if isinstance(details, dict):
                            endorsement = details.get("endorsement")
                        reports.append(
                            {
                                "snapshot_date": observed,
                                "workspace_id": workspace.get("id"),
                                "report_id": report.get("id"),
                                "report_name": report.get("name"),
                                "dataset_id": report.get("datasetId"),
                                "created_at": report.get("createdDateTime"),
                                "modified_by": report.get("modifiedBy"),
                                "endorsement": endorsement,
                                "endorsement_observed": True,
                                "users_observed": "users" in report,
                                "run_id": extract.run_id,
                            }
                        )
                        for user in report.get("users") or []:
                            access.append(
                                {
                                    "snapshot_date": observed,
                                    "workspace_id": workspace.get("id"),
                                    "item_id": report.get("id"),
                                    "principal_id": user.get("identifier") or user.get("graphId"),
                                    "access_right": user.get("reportUserAccessRight"),
                                    "principal_type": user.get("principalType") or "User",
                                    "evidence": "scan_item_user",
                                    "run_id": extract.run_id,
                                }
                            )
                    for dataset in workspace.get("datasets") or []:
                        models.append(
                            {
                                "snapshot_date": observed,
                                "workspace_id": workspace.get("id"),
                                "model_id": dataset.get("id"),
                                "model_name": dataset.get("name"),
                                "configured_by": dataset.get("configuredBy"),
                                "gateway_id": dataset.get("gatewayId"),
                                "gateway_observed": "gatewayId" in dataset,
                                "created_at": dataset.get("createdDate"),
                                "run_id": extract.run_id,
                            }
                        )
        elif extract.source_id == "fabric.admin_workspaces":
            for payload in _payloads(extract):
                rows = payload.get("workspaces", []) if isinstance(payload, dict) else payload
                for workspace in rows or []:
                    tags = workspace.get("tags") or []
                    fabric_workspaces.append(
                        {
                            "snapshot_date": observed,
                            "workspace_id": workspace.get("id"),
                            "workspace_name": workspace.get("name"),
                            "workspace_type": workspace.get("type"),
                            "state": workspace.get("state"),
                            "capacity_id": workspace.get("capacityId"),
                            "tags": ",".join(tag.get("displayName", "") for tag in tags),
                            "run_id": extract.run_id,
                        }
                    )
        elif extract.source_id == "fabric.items":
            workspace_id = None
            match = GROUP_RE.search(extract.request)
            if match:
                workspace_id = match.group(1)
            for payload in _payloads(extract):
                rows = payload.get("value", payload.get("items", [])) if isinstance(payload, dict) else []
                for item in rows:
                    fabric_items.append(
                        {
                            "snapshot_date": observed,
                            "workspace_id": workspace_id or item.get("folderId"),
                            "item_id": item.get("id"),
                            "item_name": item.get("displayName"),
                            "item_type": item.get("type"),
                            "run_id": extract.run_id,
                        }
                    )
        elif extract.source_id == "powerbi.capacities":
            for payload in _payloads(extract):
                rows = payload.get("value", payload if isinstance(payload, list) else [])
                for row in rows or []:
                    capacities.append(
                        {
                            "snapshot_date": observed,
                            "capacity_id": row.get("id"),
                            "capacity_name": row.get("displayName"),
                            "sku": row.get("sku"),
                            "state": row.get("state"),
                            "region": row.get("region"),
                            "run_id": extract.run_id,
                        }
                    )
        elif extract.source_id == "powerbi.gateways":
            for payload in _payloads(extract):
                rows = payload.get("value", payload if isinstance(payload, list) else [])
                for row in rows or []:
                    gateways.append(
                        {
                            "snapshot_date": observed,
                            "gateway_id": row.get("id"),
                            "gateway_name": row.get("name"),
                            "gateway_status": row.get("gatewayStatus"),
                            "run_id": extract.run_id,
                        }
                    )
        elif extract.source_id == "graph.users":
            for payload in _payloads(extract):
                for row in payload.get("value", []) if isinstance(payload, dict) else []:
                    users.append(
                        {
                            "snapshot_date": observed,
                            "user_id": row.get("id"),
                            "display_name": row.get("displayName"),
                            "user_principal_name": row.get("userPrincipalName"),
                            "account_enabled": row.get("accountEnabled"),
                            "user_type": row.get("userType"),
                            "run_id": extract.run_id,
                        }
                    )
        elif extract.source_id == "graph.license_details":
            match = USER_RE.search(extract.request)
            user_id = match.group(1) if match else None
            if user_id and observed:
                license_users.add((observed, user_id))
            for payload in _payloads(extract):
                for row in payload.get("value", []) if isinstance(payload, dict) else []:
                    licenses.append(
                        {
                            "snapshot_date": observed,
                            "user_id": user_id,
                            "sku_part_number": row.get("skuPartNumber"),
                            "sku_id": row.get("skuId"),
                            "run_id": extract.run_id,
                        }
                    )
                if user_id and isinstance(payload, dict) and not payload.get("value"):
                    licenses.append(
                        {
                            "snapshot_date": observed,
                            "user_id": user_id,
                            "sku_part_number": None,
                            "sku_id": None,
                            "run_id": extract.run_id,
                        }
                    )
        elif extract.source_id == "powerbi.workspace_access":
            match = GROUP_RE.search(extract.request)
            workspace_id = match.group(1) if match else None
            access_extracts.append({"snapshot_date": observed, "workspace_id": workspace_id, "run_id": extract.run_id})
            for payload in _payloads(extract):
                rows = payload.get("value", payload if isinstance(payload, list) else [])
                for row in rows or []:
                    access.append(
                        {
                            "snapshot_date": observed,
                            "workspace_id": workspace_id,
                            "item_id": None,
                            "principal_id": row.get("identifier"),
                            "access_right": row.get("groupUserAccessRight"),
                            "principal_type": row.get("principalType"),
                            "evidence": "workspace_access",
                            "run_id": extract.run_id,
                        }
                    )
        elif extract.source_id == "powerbi.activity_events":
            start = date.fromisoformat(extract.observation_start)
            end = date.fromisoformat(extract.observation_end)
            cursor = start
            while cursor <= end:
                coverage_days.add(cursor.isoformat())
                cursor += timedelta(days=1)
            for payload in _payloads(extract):
                if not isinstance(payload, dict):
                    continue
                for event in payload.get("activityEventEntities") or []:
                    activity_raw.append(
                        {
                            "event_id": event.get("Id"),
                            "creation_time": event.get("CreationTime"),
                            "operation": event.get("Operation") or event.get("Activity"),
                            "user_id": event.get("UserId"),
                            "workspace_id": event.get("WorkspaceId"),
                            "report_id": event.get("ReportId"),
                            "dataset_id": event.get("DatasetId"),
                            "delivery_window_end": extract.observation_end,
                            "extracted_at": extract.extracted_at,
                            "run_id": extract.run_id,
                        }
                    )
        elif extract.source_id == "powerbi.refresh_history":
            match = DATASET_RE.search(extract.request)
            model_id = match.group(1) if match else None
            group = GROUP_RE.search(extract.request)
            refresh_extracts.append(
                {
                    "snapshot_date": observed,
                    "model_id": model_id,
                    "workspace_id": group.group(1) if group else None,
                    "source_coverage": extract.source_coverage,
                    "run_id": extract.run_id,
                }
            )
            for payload in _payloads(extract):
                rows = payload.get("value", []) if isinstance(payload, dict) else []
                for row in rows or []:
                    refreshes_raw.append(
                        {
                            "request_id": row.get("requestId"),
                            "model_id": model_id,
                            "status": row.get("status"),
                            "start_time": row.get("startTime"),
                            "end_time": row.get("endTime"),
                            "refresh_type": row.get("refreshType"),
                            "observed_on": observed,
                            "source_coverage": extract.source_coverage,
                            "run_id": extract.run_id,
                        }
                    )

    supplementary: dict[str, list[dict]] = {}
    documents: dict[str, dict] = {}
    for extract in trusted:
        if not extract.source_id.startswith("supplementary."):
            continue
        records, document = _supplementary_records(extract)
        if document is not None:
            documents[extract.source_id] = document
        else:
            supplementary[extract.source_id] = records

    activity, activity_duplicates = _dedupe(activity_raw, "event_id")
    refreshes, refresh_duplicates = _dedupe_refresh(refreshes_raw)
    incidents, incident_duplicates = _dedupe(supplementary.get("supplementary.incidents", []), "incident_id")

    quarantine = []
    capacity_rows = []
    for row in supplementary.get("supplementary.capacity_performance", []):
        normal = int(row.get("normal_operations") or 0)
        delayed = int(row.get("delayed_operations") or 0)
        rejected = int(row.get("rejected_operations") or 0)
        eligible = int(row.get("eligible_operations") or 0)
        if normal + delayed + rejected != eligible or delayed < 0 or rejected < 0:
            quarantine.append({"source_id": "supplementary.capacity_performance", "reason": "operation_counts_do_not_reconcile", "record_key": f"{row.get('capacity_id')}|{row.get('hour_start')}"})
            continue
        capacity_rows.append(row)

    expected_days = []
    cursor = date(2026, 4, 1)
    while cursor <= date(2026, 12, 15):
        expected_days.append(cursor.isoformat())
        cursor += timedelta(days=1)
    missing_days = [day for day in expected_days if day not in coverage_days]

    tables = {
        "workspace_snapshot": workspaces,
        "report_snapshot": reports,
        "model_snapshot": models,
        "fabric_workspace_snapshot": fabric_workspaces,
        "fabric_item_snapshot": fabric_items,
        "capacity_snapshot": capacities,
        "gateway_snapshot": gateways,
        "user_snapshot": users,
        "license_detail": licenses,
        "access_assignment": access,
        "access_extract": access_extracts,
        "activity_event": activity,
        "refresh_attempt": refreshes,
        "refresh_extract": refresh_extracts,
        "ownership": supplementary.get("supplementary.ownership_registry", []),
        "item_permission": supplementary.get("supplementary.item_permissions", []),
        "content_lifecycle": supplementary.get("supplementary.content_lifecycle", []),
        "freshness_requirement": supplementary.get("supplementary.freshness_requirements", []),
        "gateway_architecture": supplementary.get("supplementary.gateway_architecture", []),
        "gateway_interval": supplementary.get("supplementary.gateway_availability", []),
        "incident": incidents,
        "capacity_hour": capacity_rows,
        "license_expenditure": supplementary.get("supplementary.license_expenditure", []),
        "capacity_expenditure": supplementary.get("supplementary.capacity_expenditure", []),
        "workload_requirement": supplementary.get("supplementary.workload_requirements", []),
        "governance_exception": supplementary.get("supplementary.governance_exceptions", []),
        "approved_external_admin": supplementary.get("supplementary.approved_external_admins", []),
        "quarantine": quarantine,
        "activity_coverage_day": _coverage_rows(runtime_root, expected_days, coverage_days, extracts),
        "ingestion_execution": [
            {
                "source_id": item.source_id,
                "run_id": item.run_id,
                "period": item.period,
                "observation_start": item.observation_start,
                "observation_end": item.observation_end,
                "observation_at": item.observation_at,
                "extracted_at": item.extracted_at,
                "completeness_status": item.completeness_status,
                "logical_commit": item.logical_commit,
                "source_coverage": item.source_coverage,
                "trusted": item.trusted,
                "checksum_ok": item.checksum_ok,
                "request": item.request,
            }
            for item in extracts
        ],
    }
    for name, rows in tables.items():
        _write(silver / f"{name}.parquet", rows)
    (silver / "documents.json").write_text(json.dumps(documents, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    summary = {
        "physical_extracts": len(extracts),
        "trusted_extracts": len(trusted),
        "checksum_failures": sum(1 for item in extracts if not item.checksum_ok),
        "incomplete_extracts": sum(1 for item in extracts if item.completeness_status != "complete"),
        "activity_rows_before": len(activity_raw),
        "activity_rows_after": len(activity),
        "activity_duplicates": activity_duplicates,
        "refresh_rows_before": len(refreshes_raw),
        "refresh_rows_after": len(refreshes),
        "refresh_duplicates": refresh_duplicates,
        "incident_duplicates": incident_duplicates,
        "quarantined_records": len(quarantine),
        "missing_activity_days": missing_days,
        "license_extracts": len(license_users),
        "table_rows": {name: len(rows) for name, rows in tables.items()},
    }
    (silver / "silver-summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def _coverage_rows(runtime_root: Path, expected_days: list[str], coverage_days: set[str], extracts: list[BronzeExtract]) -> list[dict]:
    recovery_path = runtime_root / "recovery-summary.json"
    recovered_day = None
    recovered_at = None
    if recovery_path.is_file():
        recovery = json.loads(recovery_path.read_text(encoding="utf-8"))
        recovered_day = recovery.get("recovered_day")
        recovered_at = recovery.get("available_at")
    rows = []
    for day in expected_days:
        covered = day in coverage_days
        available_at = f"{day}T23:59:59Z" if covered else None
        if covered and day == recovered_day and recovered_at:
            available_at = recovered_at
        rows.append({"activity_date": day, "available_at": available_at, "covered": covered, "recovered": day == recovered_day and covered})
    return rows


def _dedupe(rows: list[dict], key: str) -> tuple[list[dict], int]:
    seen = {}
    duplicates = 0
    for row in rows:
        identity = row.get(key)
        if identity in seen:
            duplicates += 1
            continue
        seen[identity] = row
    return list(seen.values()), duplicates


def _dedupe_refresh(rows: list[dict]) -> tuple[list[dict], int]:
    seen = {}
    duplicates = 0
    for row in rows:
        identity = (row.get("model_id"), row.get("request_id"))
        if identity in seen:
            duplicates += 1
            previous = seen[identity]
            if (row.get("observed_on") or "") >= (previous.get("observed_on") or ""):
                seen[identity] = row
            continue
        seen[identity] = row
    return list(seen.values()), duplicates
