"""Versioned acquisition observation contract."""

from __future__ import annotations

import hashlib
from platform_intelligence.bronze_storage import EVIDENCE_CONTRACT_VERSION, OBSERVATION_CONTRACT_VERSION
from platform_intelligence.models import redact_headers

ALLOWED_ORIGINS = {
    "simulated_api",
    "simulator",
    "enterprise_http",
    "historical_replay",
    "supplementary",
    "external_telemetry",
    "framework_generated",
    "derived_inspection",
    "legacy_import",
}


def observation_id_for(run_id: str, source_id: str, sequence: int, resource_id: str, checksum: str, period: str, configuration_fingerprint: str = "", requested_format: str = "", acquired_at: str = "", acquisition_execution_id: str = "") -> str:
    material = f"{run_id}|{source_id}|{sequence}|{resource_id}|{checksum}|{period}|{configuration_fingerprint}|{requested_format}|{acquired_at}|{acquisition_execution_id}"
    return "obs-" + hashlib.sha256(material.encode("utf-8")).hexdigest()[:32]


def _null_if_unknown(value):
    return None if value in {"", None} else value


def build_observation(
    *,
    run_id: str,
    source_id: str,
    sequence: int,
    body: bytes | None,
    metadata: dict,
    payload_ref: dict | None,
    status_code: int | None,
    completeness: str | None = None,
    resource_id: str = "",
    workspace_id: str | None = None,
    definition_format: str | None = None,
    definition_fingerprint: str | None = None,
    request: dict | None = None,
    response_headers: dict | None = None,
    origin: str | None = None,
) -> dict:
    checksum = payload_ref["sha256"] if payload_ref else None
    period = str(metadata.get("period") or "")
    requested_format = metadata.get("requested_format")
    if requested_format is None:
        for item in metadata.get("query") or []:
            if item.get("name") == "format":
                requested_format = item.get("value")
    acquired_at = metadata.get("extracted_at") or metadata.get("acquired_at")
    acquisition_execution_id = str(metadata.get("acquisition_execution_id") or run_id)
    observation_run_id = str(metadata.get("run_id") or run_id)
    observation_id = observation_id_for(
        observation_run_id,
        source_id,
        sequence,
        resource_id or "",
        checksum or "none",
        period,
        str(metadata.get("capability_fingerprint") or metadata.get("configuration_fingerprint") or ""),
        str(requested_format or ""),
        str(acquired_at or ""),
        acquisition_execution_id,
    )
    origin_value = origin or metadata.get("evidence_origin") or metadata.get("origin")
    if origin_value in {"historical_fixture", "historical_replay"}:
        origin_value = "historical_replay"
    elif origin_value == "simulator":
        origin_value = "simulated_api"
    request = request or metadata.get("request_context")
    return {
        "contract_version": OBSERVATION_CONTRACT_VERSION,
        "evidence_contract_version": EVIDENCE_CONTRACT_VERSION,
        "observation_id": observation_id,
        "run_id": observation_run_id,
        "acquisition_execution_id": acquisition_execution_id,
        "task_id": metadata.get("task_id") or f"{source_id}:{resource_id or sequence}",
        "source_id": source_id,
        "source_contract_version": metadata.get("source_contract_version"),
        "catalog_version": metadata.get("catalog_version"),
        "tenant_id": metadata.get("tenant_id") or "kinfield-fictional",
        "resource_type": metadata.get("resource_type"),
        "resource_id": _null_if_unknown(resource_id or metadata.get("resource_id") or metadata.get("report_id") or metadata.get("semantic_model_id")),
        "workspace_id": _null_if_unknown(workspace_id or metadata.get("workspace_id")),
        "parent_resource_id": metadata.get("parent_resource_id"),
        "request": {
            "method": None if not request else request.get("method"),
            "destination": None if not request else request.get("destination"),
            "sanitized_url": None if not request else request.get("sanitized_url"),
            "parameters": None if not request else request.get("parameters"),
            "headers": None if not request else redact_headers(request.get("headers") or {}),
            "body_reference": None if not request else request.get("body_reference"),
            "api_family": None if not request else request.get("api_family"),
            "authentication_audience": None if not request else request.get("authentication_audience"),
            "acquisition_mode": metadata.get("acquisition_mode"),
            "capability_configuration": metadata.get("capability_configuration") or metadata.get("scanner_capabilities") or metadata.get("report_definition_capabilities") or metadata.get("semantic_model_definition_capabilities"),
            "configuration_fingerprint": metadata.get("capability_fingerprint") or metadata.get("configuration_fingerprint"),
        },
        "timing": {
            "request_start_time": metadata.get("request_start_time"),
            "response_receipt_time": metadata.get("response_receipt_time"),
            "acquisition_completion_time": acquired_at,
            "source_observation_time": metadata.get("source_observation_time") or metadata.get("observation_at"),
            "evidence_availability_time": metadata.get("evidence_availability_time") or acquired_at,
            "persistence_time": metadata.get("persistence_time") or acquired_at,
            "duration_ms": metadata.get("duration_ms"),
            "source_observation_time_origin": "source_reported" if metadata.get("source_observation_time") or metadata.get("observation_at") else None,
        },
        "response": {
            "status_code": status_code,
            "headers": None if response_headers is None else redact_headers(response_headers),
            "content_type": None if not response_headers else response_headers.get("Content-Type") or response_headers.get("content-type"),
            "payload_reference": None if not payload_ref else payload_ref.get("reference"),
            "payload_id": None if not payload_ref else payload_ref.get("payload_id"),
            "original_byte_checksum": checksum,
            "payload_length": None if body is None else len(body),
            "definition_format": definition_format,
            "definition_content_fingerprint": definition_fingerprint,
            "requested_format": requested_format,
        },
        "outcome": {
            "acquisition_status": completeness or metadata.get("acquisition_status"),
            "completeness": completeness or metadata.get("completeness"),
            "restriction": metadata.get("restriction"),
            "error_classification": metadata.get("error_classification"),
            "retry": metadata.get("retry"),
            "recovery": metadata.get("recovery"),
            "historical_comparison": metadata.get("historical_comparison"),
            "limitations": metadata.get("limitations") or [],
        },
        "provenance": {
            "origin": origin_value,
            "simulator_version": metadata.get("simulator_version"),
            "tenant_state_version": metadata.get("tenant_state_version"),
            "supplementary_source_id": source_id if origin_value == "supplementary" else None,
            "external_telemetry_source_id": source_id if origin_value == "external_telemetry" else None,
            "operation_id": metadata.get("operation_id"),
            "legacy_path": metadata.get("legacy_path"),
            "reconstruction_limitation": metadata.get("reconstruction_limitation"),
        },
        "page": {
            "sequence": sequence,
            "continuation_reference": metadata.get("continuation_reference"),
            "parent_task_id": metadata.get("parent_task_id"),
        },
    }


def sanitized_observation(observation: dict) -> dict:
    cleaned = json_clone(observation)
    response = cleaned.get("response") or {}
    response.pop("payload_bytes", None)
    request = cleaned.get("request") or {}
    request["headers"] = redact_headers(request.get("headers") or {})
    if request.get("destination"):
        request["destination"] = request.get("sanitized_url") or request.get("destination")
    page = cleaned.get("page") or {}
    if page.get("continuation_reference"):
        page["continuation_reference"] = "[redacted]"
    return cleaned


def json_clone(payload: dict) -> dict:
    import json

    return json.loads(json.dumps(payload))
