"""Non-destructive import of legacy Bronze evidence into the versioned store."""

from __future__ import annotations

from pathlib import Path

from platform_intelligence.bronze_layer import BronzeEvidenceLayer
from platform_intelligence.bronze_reader import discover_bronze


def import_legacy_bronze(runtime_root: Path) -> dict:
    layer = BronzeEvidenceLayer(runtime_root)
    imported = 0
    skipped = 0
    limitations = []
    for extract in discover_bronze(runtime_root):
        for index, payload_path in enumerate(extract.payloads, start=1):
            body = payload_path.read_bytes()
            metadata = {
                "origin": "legacy_import",
                "evidence_origin": "legacy_import",
                "legacy_path": payload_path.relative_to(runtime_root).as_posix() if payload_path.is_relative_to(runtime_root) else str(payload_path),
                "extracted_at": extract.extracted_at,
                "observation_at": extract.observation_at,
                "evidence_availability_time": extract.extracted_at,
                "completeness": extract.completeness_status,
                "reconstruction_limitation": "Legacy Bronze did not originally persist complete request context. Request fields remain unavailable unless present in the legacy log.",
                "period": extract.period,
            }
            if extract.request:
                metadata["legacy_request_from_log"] = extract.request
            before = len(layer.store.list_observations())
            layer.persist_payload(
                source_id=extract.source_id,
                period=extract.period,
                run_id=extract.run_id,
                sequence=index,
                body=body,
                metadata=metadata,
                status_code=200,
                completeness=extract.completeness_status,
            )
            after = len(layer.store.list_observations())
            if after > before:
                imported += 1
            else:
                skipped += 1
        if not extract.request:
            limitations.append(f"{extract.source_id}:{extract.run_id}: request context unavailable")
    return {
        "imported_observations": imported,
        "unchanged_existing_observations": skipped,
        "legacy_extracts": len(discover_bronze(runtime_root)),
        "originals_modified": False,
        "limitations": limitations[:20],
    }
