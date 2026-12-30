"""Intake for original demonstration files. These are not Microsoft API responses."""

from __future__ import annotations

import json
from pathlib import Path

from platform_intelligence.bronze import BronzeStore, sha256_bytes
from platform_intelligence.clock import Clock
from platform_intelligence.config import SourceSpec
from platform_intelligence.logbook import ExecutionLog
from platform_intelligence.models import ExtractionResult, StoredArtifact


def _field_ok(record: dict, name: str, expected: str) -> bool:
    optional = expected.endswith("_optional")
    if optional:
        expected = expected[: -len("_optional")]
        if name not in record or record[name] in (None, ""):
            return True
    elif name not in record:
        return False
    return _check_type(record[name], expected)


def _check_type(value, expected: str) -> bool:
    if expected == "string":
        return isinstance(value, str) and bool(value)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "int":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "bool":
        return isinstance(value, bool)
    return True


def _period(payload: dict) -> str:
    if isinstance(payload.get("document"), dict):
        document = payload["document"]
        if "period_start" in document and "period_end" in document:
            return f"{document['period_start']}_{document['period_end']}"
        return str(document.get("version", "document"))
    records = payload.get("records", [])
    if records and isinstance(records, list) and isinstance(records[0], dict):
        start = records[0].get("period_start")
        end = records[0].get("period_end")
        if start and end:
            return f"{start}_{end}"
    return "supplementary"


def _validate(source: SourceSpec, payload: dict) -> tuple[str, str, int, int]:
    if payload.get("source_id") != source.id:
        return "quarantined", "source_id does not match the registry.", 0, 0
    classification = payload.get("classification", source.classification)
    if classification != source.classification:
        return "quarantined", "classification does not match the registry.", 0, 0
    fields = source.raw.get("fields", {})
    if source.strategy == "supplementary_document":
        document = payload.get("document")
        if not isinstance(document, dict):
            return "quarantined", "A document object is required.", 0, 0
        missing = [name for name in fields if not _field_ok(document, name, fields[name])]
        if missing:
            return "quarantined", "Document fields failed validation: " + ", ".join(missing), 0, 0
        return "succeeded", "", 1, 0
    records = payload.get("records")
    if not isinstance(records, list):
        return "quarantined", "A records array is required.", 0, 0
    invalid = 0
    for record in records:
        if not isinstance(record, dict):
            invalid += 1
            continue
        if any(not _field_ok(record, name, fields[name]) for name in fields):
            invalid += 1
    if invalid and invalid == len(records):
        return "quarantined", "Every record failed validation.", 0, invalid
    if invalid:
        return "partial", f"{invalid} record(s) failed validation.", len(records) - invalid, invalid
    if not records:
        return "empty", "", 0, 0
    return "succeeded", "", len(records), 0


def intake_file(source: SourceSpec, project_root: Path, store: BronzeStore, log: ExecutionLog, clock: Clock, run_id: str) -> ExtractionResult:
    relative = source.raw["file"]
    path = project_root / relative
    log.event("supplementary_intake_started", source_id=source.id, file=relative)
    if not path.is_file():
        log.event("supplementary_missing", source_id=source.id, file=relative)
        return ExtractionResult(
            status="failed",
            error_class="missing_supplementary",
            error_detail=f"Missing supplementary file: {relative}",
            complete=False,
        )
    original = path.read_bytes()
    checksum = sha256_bytes(original)
    try:
        payload = json.loads(original.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        payload = None
    period = _period(payload) if isinstance(payload, dict) else "invalid"
    copied = store.write_bytes(
        (source.id, period, run_id, "original.json"),
        original,
        metadata={"run_id": run_id, "acquisition_execution_id": run_id, "extracted_at": clock.now().isoformat(), "evidence_availability_time": clock.now().isoformat(), "origin": "supplementary", "evidence_origin": "supplementary"},
    )
    artifact = StoredArtifact(copied, checksum, None, 200, len(original))
    if not isinstance(payload, dict):
        quarantine = {"reason": "The file is not a JSON object.", "source_id": source.id}
        store.write_bytes((source.id, period, run_id, "quarantine.json"), json.dumps(quarantine).encode("utf-8"))
        log.event("supplementary_quarantined", source_id=source.id, reason="invalid json")
        return ExtractionResult(
            status="failed",
            error_class="quarantined",
            error_detail="The supplementary file is not a JSON object.",
            artifacts=[artifact],
            page_count=1,
            payload_sha256=checksum,
            complete=False,
        )
    status, detail, valid_count, invalid_count = _validate(source, payload)
    if invalid_count:
        quarantine = {"reason": detail, "invalid_records": invalid_count, "valid_records": valid_count}
        store.write_bytes((source.id, period, run_id, "quarantine.json"), json.dumps(quarantine).encode("utf-8"))
    complete = status in {"succeeded", "empty"}
    error_class = "none" if complete else "quarantined"
    log.event(
        "supplementary_intake_finished",
        source_id=source.id,
        status=status,
        checksum=checksum,
        valid_records=valid_count,
        invalid_records=invalid_count,
    )
    return ExtractionResult(
        status=status if status != "quarantined" else "failed",
        error_class=error_class,
        error_detail=detail,
        artifacts=[artifact],
        record_count=valid_count,
        page_count=1,
        complete=complete,
        payload_sha256=checksum,
        observation_start=period if "_" in period else None,
        observation_end=period.split("_", 1)[1] if "_" in period else None,
        extra={
            "invalid_records": invalid_count,
            "intake": status,
            "classification": source.classification,
            "period": period,
            "source_file_bytes": len(original),
            "source_file_sha256": checksum,
        },
    )
