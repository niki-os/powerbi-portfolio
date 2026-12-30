"""Scanner metadata completeness classification. Missing is not empty."""

from __future__ import annotations

CLASSIFICATIONS = {
    "requested_and_returned": "The capability was requested and the documented property was present.",
    "requested_and_confirmed_empty": "The capability was requested and the documented property was present as an empty collection.",
    "requested_but_partially_returned": "The capability was requested and only some artifacts returned the documented property.",
    "requested_but_unavailable": "The capability was requested and a documented retrieval error or confirmed prerequisite failure explains absence.",
    "requested_but_restricted": "The capability was requested and authorization prevented metadata return.",
    "requested_but_unsupported": "The capability was requested and the artifact or model type is documented as unsupported.",
    "requested_but_missing_unknown": "The capability was requested and the property was absent without a documented explanation.",
    "intentionally_disabled": "The capability was not requested.",
    "not_applicable": "The capability does not apply to this artifact.",
    "not_evaluated": "The response was not available for evaluation.",
}


def _flag(flags: dict[str, bool], name: str) -> bool:
    return bool(flags.get(name))


def _collection_status(requested: bool, present: bool, value, error: str | None = None) -> str:
    if not requested:
        return "intentionally_disabled"
    if error:
        lowered = error.lower()
        if "unsupported" in lowered:
            return "requested_but_unsupported"
        return "requested_but_unavailable"
    if not present:
        return "requested_but_missing_unknown"
    if value == []:
        return "requested_and_confirmed_empty"
    return "requested_and_returned"


def assess_scan_payload(payload: dict | None, flags: dict[str, bool], requested_workspaces: list[str] | None = None) -> dict:
    if not isinstance(payload, dict):
        return {
            "status": "not_evaluated",
            "classifications": CLASSIFICATIONS,
            "flags": flags,
            "detail": "Scan result payload was not available.",
        }
    workspaces = payload.get("workspaces") if isinstance(payload.get("workspaces"), list) else []
    returned_ids = [str(item.get("id")) for item in workspaces if isinstance(item, dict) and item.get("id")]
    requested = list(requested_workspaces or returned_ids)
    missing = sorted(set(requested) - set(returned_ids))
    models = []
    reports = []
    for workspace in workspaces:
        if not isinstance(workspace, dict):
            continue
        for report in workspace.get("reports") or []:
            if isinstance(report, dict):
                reports.append(report)
        for dataset in workspace.get("datasets") or []:
            if isinstance(dataset, dict):
                models.append(dataset)
    unique_models = {}
    for model in models:
        model_id = str(model.get("id") or "")
        if model_id and model_id not in unique_models:
            unique_models[model_id] = model
    schema_counts = {key: 0 for key in CLASSIFICATIONS}
    expression_counts = {key: 0 for key in CLASSIFICATIONS}
    lineage_counts = {key: 0 for key in CLASSIFICATIONS}
    access_counts = {key: 0 for key in CLASSIFICATIONS}
    model_rows = []
    for model_id, model in unique_models.items():
        schema_status = _collection_status(_flag(flags, "dataset_schema"), "tables" in model, model.get("tables"), model.get("schemaRetrievalError"))
        expression_present = "expressions" in model or any(isinstance(table, dict) and "source" in table for table in (model.get("tables") or []))
        expression_value = model.get("expressions") if "expressions" in model else None
        if _flag(flags, "dataset_expressions") and not _flag(flags, "dataset_schema"):
            expression_status = "requested_but_unavailable"
        else:
            expression_status = _collection_status(
                _flag(flags, "dataset_expressions"),
                expression_present,
                expression_value if expression_value is not None else (model.get("tables") if expression_present else None),
                model.get("schemaRetrievalError") if _flag(flags, "dataset_expressions") else None,
            )
            if _flag(flags, "dataset_expressions") and expression_present and expression_value == [] and not any(
                isinstance(table, dict) and table.get("source") for table in (model.get("tables") or [])
            ):
                expression_status = "requested_and_confirmed_empty"
        lineage_present = any(key in model for key in ("upstreamDataflows", "upstreamDatasets", "upstreamDatamarts", "datasourceUsages"))
        lineage_status = _collection_status(_flag(flags, "lineage"), lineage_present, model.get("upstreamDataflows") if "upstreamDataflows" in model else model.get("upstreamDatasets"))
        access_status = _collection_status(_flag(flags, "artifact_users"), "users" in model, model.get("users"))
        schema_counts[schema_status] += 1
        expression_counts[expression_status] += 1
        lineage_counts[lineage_status] += 1
        access_counts[access_status] += 1
        model_rows.append(
            {
                "model_id": model_id,
                "schema": schema_status,
                "expressions": expression_status,
                "lineage": lineage_status,
                "artifact_users": access_status,
                "schema_retrieval_error": model.get("schemaRetrievalError"),
                "schema_may_not_be_up_to_date": model.get("schemaMayNotBeUpToDate"),
            }
        )
    report_access = {key: 0 for key in CLASSIFICATIONS}
    for report in reports:
        report_access[_collection_status(_flag(flags, "artifact_users"), "users" in report, report.get("users"))] += 1
    datasource_status = _collection_status(
        _flag(flags, "datasource_details"),
        "datasourceInstances" in payload,
        payload.get("datasourceInstances"),
    )
    detailed_complete = (
        not missing
        and schema_counts["requested_but_missing_unknown"] == 0
        and schema_counts["requested_but_unavailable"] == 0
        and schema_counts["requested_but_unsupported"] == 0
        and schema_counts["requested_but_partially_returned"] == 0
        and expression_counts["requested_but_missing_unknown"] == 0
        and expression_counts["requested_but_unavailable"] == 0
    )
    return {
        "status": "complete" if not missing else "partial",
        "inventory_complete": not missing,
        "detailed_metadata_complete": detailed_complete and not missing,
        "flags": flags,
        "workspaces_requested": len(requested),
        "workspaces_returned": len(returned_ids),
        "workspaces_missing": missing,
        "reports_observed": len({str(item.get("id")) for item in reports if item.get("id")}),
        "semantic_models_observed": len(unique_models),
        "schema": schema_counts,
        "expressions": expression_counts,
        "lineage": lineage_counts,
        "model_artifact_users": access_counts,
        "report_artifact_users": report_access,
        "datasource_details": datasource_status,
        "models": model_rows,
        "classifications": CLASSIFICATIONS,
        "notes": [
            "A completed scan is not the same as complete detailed metadata.",
            "A missing property is not an empty collection.",
            "Unavailable expressions are not blank expressions.",
            "Unavailable artifact access is not proof that an artifact is unshared.",
            "Unavailable schema is not proof that a model has no tables.",
            "Semantic model coverage counts unique model identifiers.",
        ],
    }


def merge_assessments(assessments: list[dict], flags: dict[str, bool]) -> dict:
    if not assessments:
        return assess_scan_payload(None, flags)
    merged = assess_scan_payload({"workspaces": []}, flags, [])
    models = {}
    reports = 0
    missing = []
    requested = 0
    returned = 0
    datasource_statuses = []
    for item in assessments:
        requested += int(item.get("workspaces_requested") or 0)
        returned += int(item.get("workspaces_returned") or 0)
        missing.extend(item.get("workspaces_missing") or [])
        reports += int(item.get("reports_observed") or 0)
        datasource_statuses.append(item.get("datasource_details"))
        for model in item.get("models") or []:
            models[model["model_id"]] = model
    rebuilt = assess_scan_payload({"workspaces": []}, flags, [])
    rebuilt["workspaces_requested"] = requested
    rebuilt["workspaces_returned"] = returned
    rebuilt["workspaces_missing"] = sorted(set(missing))
    rebuilt["reports_observed"] = reports
    rebuilt["semantic_models_observed"] = len(models)
    rebuilt["models"] = list(models.values())
    rebuilt["inventory_complete"] = not rebuilt["workspaces_missing"]
    rebuilt["status"] = "complete" if rebuilt["inventory_complete"] else "partial"
    for key in CLASSIFICATIONS:
        rebuilt["schema"][key] = sum(1 for model in models.values() if model["schema"] == key)
        rebuilt["expressions"][key] = sum(1 for model in models.values() if model["expressions"] == key)
        rebuilt["lineage"][key] = sum(1 for model in models.values() if model["lineage"] == key)
        rebuilt["model_artifact_users"][key] = sum(1 for model in models.values() if model["artifact_users"] == key)
    if datasource_statuses:
        rebuilt["datasource_details"] = (
            "requested_and_returned"
            if any(status == "requested_and_returned" for status in datasource_statuses)
            else datasource_statuses[0]
        )
    rebuilt["detailed_metadata_complete"] = rebuilt["inventory_complete"] and rebuilt["schema"].get("requested_but_missing_unknown", 0) == 0
    return rebuilt
