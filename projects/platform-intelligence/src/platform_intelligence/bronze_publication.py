"""Controlled export of approved fictional Bronze evidence."""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
from pathlib import Path

from platform_intelligence.bronze_errors import BronzePublicationError
from platform_intelligence.bronze_inspection import write_definition_inspection
from platform_intelligence.bronze_layer import BronzeEvidenceLayer
from platform_intelligence.bronze_observations import sanitized_observation
from platform_intelligence.bronze_storage import sha256_bytes

APPROVED_ORIGINS = {"simulated_api", "simulator", "historical_replay", "supplementary", "legacy_import"}
PROHIBITED = ("bearer ", "client_secret", "access_token", "-----begin")


def _reject_if_unsafe(observation: dict, payload: bytes | None) -> None:
    origin = ((observation.get("provenance") or {}).get("origin") or "").lower()
    if origin not in APPROVED_ORIGINS:
        raise BronzePublicationError(f"Origin {origin or 'unknown'} is not eligible for publication.")
    text = "" if payload is None else payload.decode("utf-8", errors="ignore").lower()
    headers = json.dumps((observation.get("request") or {}).get("headers") or {}).lower()
    for token in PROHIBITED:
        if token in text or token in headers:
            raise BronzePublicationError("Publication rejected prohibited credential material.")


def export_samples(runtime_root: Path, destination: Path, *, baseline_id: str) -> dict:
    layer = BronzeEvidenceLayer(runtime_root)
    readme_text = None
    readme_path = destination / "README.md"
    if readme_path.is_file():
        readme_text = readme_path.read_text(encoding="utf-8")
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True, exist_ok=True)
    if readme_text:
        (destination / "README.md").write_text(readme_text, encoding="utf-8")
    observations = layer.store.list_observations()
    if not observations:
        raise BronzePublicationError("No Bronze observations are available to export.")
    selected = {}
    index_rows = []
    ranked = sorted(
        observations,
        key=lambda item: (
            0 if (item.get("outcome") or {}).get("completeness") == "complete" and (item.get("response") or {}).get("payload_id") else 1,
            0 if not _has_continuation(layer, item) else 1,
            0 if item.get("source_id") != "powerbi.workspace_scanner" else -int((item.get("response") or {}).get("payload_length") or 0),
            item.get("source_id") or "",
            item.get("observation_id") or "",
        ),
    )
    for observation in ranked:
        origin = (observation.get("provenance") or {}).get("origin")
        payload_id = (observation.get("response") or {}).get("payload_id")
        payload = layer.store.get_payload(payload_id) if payload_id else None
        _reject_if_unsafe(observation, payload)
        source_id = observation["source_id"]
        if source_id in selected:
            continue
        selected[source_id] = observation
        category = _category(source_id)
        folder = destination / category / source_id
        folder.mkdir(parents=True, exist_ok=True)
        observation_name = "observation.json"
        (folder / observation_name).write_text(json.dumps(sanitized_observation(observation), indent=2, sort_keys=True) + "\n", encoding="utf-8")
        sample_name = None
        checksum = None
        classification = "observation_without_payload"
        if payload is not None and _has_continuation(layer, observation):
            sample_name = "derived-response-without-continuation.json"
            derived_payload = _without_continuation(payload)
            (folder / sample_name).write_bytes(derived_payload)
            checksum = sha256_bytes(payload)
            classification = "derived"
        elif payload is not None:
            sample_name = "original-response.json" if payload[:1] in {b"{", b"["} else "original-response.bin"
            (folder / sample_name).write_bytes(payload)
            checksum = sha256_bytes(payload)
            if checksum != payload_id:
                raise BronzePublicationError("Exported payload checksum does not match stored identity.")
            classification = "original"
        if source_id in {"fabric.report_definition", "fabric.semantic_model_definition"} and payload is not None:
            inspection = write_definition_inspection(runtime_root, observation["observation_id"])
            derived = destination / "inspection" / source_id
            derived.mkdir(parents=True, exist_ok=True)
            (derived / "inventory.json").write_text(json.dumps(inspection, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            src = layer.store.inspection_root / __import__("hashlib").sha256(f"{source_id}|{observation.get('resource_id') or observation['observation_id']}".encode("utf-8")).hexdigest()[:12]
            if src.is_dir():
                for path in src.rglob("*"):
                    if path.is_file() and path.name != "inventory.json":
                        target = derived / path.relative_to(src)
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(path.read_bytes())
        index_rows.append(
            {
                "source_id": source_id,
                "source_family": source_id.split(".", 1)[0],
                "evidence_origin": origin,
                "baseline_id": baseline_id,
                "sample_filename": None if sample_name is None else f"{category}/{source_id}/{sample_name}",
                "observation_filename": f"{category}/{source_id}/{observation_name}",
                "resource_type": observation.get("resource_type"),
                "resource_id": observation.get("resource_id"),
                "acquisition_outcome": (observation.get("outcome") or {}).get("completeness") or (observation.get("outcome") or {}).get("acquisition_status"),
                "classification": classification,
                "checksum": checksum,
                "limitations": "Original acquired bytes." if classification == "original" else "Derived publication copy. Continuation fields were removed. The original checksum is retained.",
            }
        )
    chosen_formats = {}
    for observation in ranked:
        source_id = observation["source_id"]
        if source_id not in {"fabric.report_definition", "fabric.semantic_model_definition"}:
            continue
        payload_id = (observation.get("response") or {}).get("payload_id")
        if not payload_id or (observation.get("outcome") or {}).get("completeness") != "complete":
            continue
        payload = layer.store.get_payload(payload_id)
        try:
            decoded = json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
        fmt = ((decoded.get("definition") or {}).get("format") or (observation.get("response") or {}).get("definition_format"))
        if not fmt:
            continue
        key = f"{source_id}:{fmt}"
        preferred = observation.get("resource_id") in {"a16f2a97-234f-0c76-a330-baca31659b4d", "ec6c7718-2445-b9e6-1172-c328b7acc143"}
        if key not in chosen_formats or preferred:
            chosen_formats[key] = observation
    for observation in chosen_formats.values():
        source_id = observation["source_id"]
        payload_id = (observation.get("response") or {}).get("payload_id")
        payload = layer.store.get_payload(payload_id)
        _reject_if_unsafe(observation, payload)
        decoded = json.loads(payload.decode("utf-8"))
        fmt = ((decoded.get("definition") or {}).get("format") or (observation.get("response") or {}).get("definition_format"))
        folder = destination / "metadata-acquisition" / "definitions" / source_id / str(fmt)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "original-response.json").write_bytes(payload)
        (folder / "observation.json").write_text(json.dumps(sanitized_observation(observation), indent=2, sort_keys=True) + "\n", encoding="utf-8")
        inspection = write_definition_inspection(runtime_root, observation["observation_id"])
        derived = destination / "inspection" / source_id / str(fmt)
        derived.mkdir(parents=True, exist_ok=True)
        (derived / "inventory.json").write_text(json.dumps(inspection, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        src = layer.store.inspection_root / __import__("hashlib").sha256(f"{source_id}|{observation.get('resource_id') or observation['observation_id']}".encode("utf-8")).hexdigest()[:12]
        if src.is_dir():
            for path in src.rglob("*"):
                if path.is_file() and path.name != "inventory.json":
                    target = derived / path.relative_to(src)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(path.read_bytes())
        index_rows.append(
            {
                "source_id": source_id,
                "source_family": source_id.split(".", 1)[0],
                "evidence_origin": (observation.get("provenance") or {}).get("origin"),
                "baseline_id": baseline_id,
                "sample_filename": f"metadata-acquisition/definitions/{source_id}/{fmt}/original-response.json",
                "observation_filename": f"metadata-acquisition/definitions/{source_id}/{fmt}/observation.json",
                "resource_type": observation.get("resource_type"),
                "resource_id": observation.get("resource_id"),
                "acquisition_outcome": (observation.get("outcome") or {}).get("completeness"),
                "classification": "original",
                "checksum": sha256_bytes(payload),
                "limitations": f"Native {fmt} definition response. Inspection files are derived.",
            }
        )
    cross = next((item for item in observations if item.get("resource_id") == "8c3a31a8-d63c-6c55-53f0-0cc6a5c14030" and (item.get("outcome") or {}).get("completeness") == "complete"), None)
    if cross is not None:
        payload = layer.store.get_payload(cross["response"]["payload_id"])
        _reject_if_unsafe(cross, payload)
        folder = destination / "metadata-acquisition" / "definitions" / "cross-workspace-report"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "original-response.json").write_bytes(payload)
        (folder / "observation.json").write_text(json.dumps(sanitized_observation(cross), indent=2, sort_keys=True) + "\n", encoding="utf-8")
        inspection = write_definition_inspection(runtime_root, cross["observation_id"])
        derived = destination / "inspection" / "cross-workspace-report"
        derived.mkdir(parents=True, exist_ok=True)
        (derived / "inventory.json").write_text(json.dumps(inspection, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        src = layer.store.inspection_root / __import__("hashlib").sha256(f"{cross['source_id']}|{cross.get('resource_id')}".encode("utf-8")).hexdigest()[:12]
        if src.is_dir():
            for path in src.rglob("*"):
                if path.is_file() and path.name != "inventory.json":
                    target = derived / path.relative_to(src)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(path.read_bytes())
        index_rows.append(
            {
                "source_id": "fabric.report_definition",
                "source_family": "fabric",
                "evidence_origin": (cross.get("provenance") or {}).get("origin"),
                "baseline_id": baseline_id,
                "sample_filename": "metadata-acquisition/definitions/cross-workspace-report/original-response.json",
                "observation_filename": "metadata-acquisition/definitions/cross-workspace-report/observation.json",
                "resource_type": "report",
                "resource_id": cross.get("resource_id"),
                "acquisition_outcome": "complete",
                "classification": "original",
                "checksum": sha256_bytes(payload),
                "limitations": "Cross-workspace report binding. Validation-only association, not a production dependency graph.",
            }
        )
    completeness_dir = destination / "acquisition-context" / "completeness"
    completeness_dir.mkdir(parents=True, exist_ok=True)
    exported_outcomes = set()
    for observation in observations:
        completeness = (observation.get("outcome") or {}).get("completeness")
        if completeness in {None, "complete"} or completeness in exported_outcomes:
            continue
        exported_outcomes.add(completeness)
        payload_id = (observation.get("response") or {}).get("payload_id")
        payload = layer.store.get_payload(payload_id) if payload_id else None
        _reject_if_unsafe(observation, payload)
        folder = completeness_dir / completeness
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "observation.json").write_text(json.dumps(sanitized_observation(observation), indent=2, sort_keys=True) + "\n", encoding="utf-8")
        if payload is not None:
            (folder / "original-response.json").write_bytes(payload)
        index_rows.append(
            {
                "source_id": observation["source_id"],
                "source_family": observation["source_id"].split(".", 1)[0],
                "evidence_origin": (observation.get("provenance") or {}).get("origin"),
                "baseline_id": baseline_id,
                "sample_filename": None if payload is None else f"acquisition-context/completeness/{completeness}/original-response.json",
                "observation_filename": f"acquisition-context/completeness/{completeness}/observation.json",
                "resource_type": observation.get("resource_type"),
                "resource_id": observation.get("resource_id"),
                "acquisition_outcome": completeness,
                "classification": "original" if payload is not None else "observation_without_payload",
                "checksum": None if payload is None else sha256_bytes(payload),
                "limitations": "Representative non-complete acquisition outcome.",
            }
        )
    catalog_path = Path(__file__).resolve().parents[2] / "config" / "contracts" / "source-catalog-2.json"
    if catalog_path.is_file():
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        published = {row["source_id"] for row in index_rows}
        for source in catalog.get("sources") or []:
            source_id = source["id"]
            if source_id in published:
                continue
            index_rows.append(
                {
                    "source_id": source_id,
                    "source_family": source.get("family") or source_id.split(".", 1)[0],
                    "evidence_origin": None,
                    "baseline_id": baseline_id,
                    "sample_filename": None,
                    "observation_filename": None,
                    "resource_type": None,
                    "resource_id": None,
                    "acquisition_outcome": source.get("lifecycle_status"),
                    "classification": "not_sampled",
                    "checksum": None,
                    "limitations": "No successful sample was published for this catalog source in this export.",
                }
            )
    manifest = {
        "baseline_id": baseline_id,
        "publication_contract": "bronze-sample-1",
        "observation_count": len(observations),
        "published_sources": sorted(selected),
        "original_versus_derived": "Files named original-response are original acquired bytes. Inspection folders are derived.",
        "limitations": [
            "Samples are fictional demonstration evidence.",
            "This sample set is not the official kinfield-evidence-4 analytical baseline.",
            "Full runtime evidence remains unpublished.",
        ],
    }
    (destination / "sample-manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with (destination / "source-index.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(index_rows[0].keys()) if index_rows else ["source_id"])
        writer.writeheader()
        writer.writerows(index_rows)
    readme = destination / "README.md"
    if not readme.is_file():
        readme.write_text(
            "# Fictional Bronze evidence samples\n\n"
            "These files are representative fictional evidence from an actual acquisition run. "
            "They are not a live Microsoft tenant extract, and they are not the official `kinfield-evidence-4` analytical baseline.\n\n"
            "Start with [source-index.csv](source-index.csv) and [sample-manifest.json](sample-manifest.json).\n",
            encoding="utf-8",
        )
    return manifest


def verify_samples(destination: Path) -> dict:
    manifest = json.loads((destination / "sample-manifest.json").read_text(encoding="utf-8"))
    failures = []
    with (destination / "source-index.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        sample = row.get("sample_filename")
        checksum = row.get("checksum")
        if sample and checksum and row.get("classification") == "original":
            path = destination / sample
            if not path.is_file():
                failures.append(f"missing {sample}")
            elif hashlib.sha256(path.read_bytes()).hexdigest() != checksum:
                failures.append(f"checksum mismatch {sample}")
        elif sample:
            path = destination / sample
            if not path.is_file():
                failures.append(f"missing {sample}")
        if row.get("classification") == "not_sampled":
            continue
        observation = destination / row["observation_filename"]
        if not observation.is_file():
            failures.append(f"missing {row['observation_filename']}")
    return {"ok": not failures, "failures": failures, "sources": len(rows), "baseline_id": manifest.get("baseline_id")}


def _without_continuation(payload: bytes) -> bytes:
    decoded = json.loads(payload.decode("utf-8"))
    if isinstance(decoded, dict):
        decoded.pop("continuationToken", None)
        decoded.pop("continuationUri", None)
        decoded.pop("@odata.nextLink", None)
        decoded["publication_note"] = "Derived publication copy. Continuation fields were removed from the original acquired response."
    return (json.dumps(decoded, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _has_continuation(layer: BronzeEvidenceLayer, observation: dict) -> bool:
    payload_id = (observation.get("response") or {}).get("payload_id")
    if not payload_id:
        return False
    text = layer.store.get_payload(payload_id).decode("utf-8", errors="ignore")
    return "continuationToken" in text or "continuationUri" in text or "$skiptoken" in text


def _category(source_id: str) -> str:
    if source_id in {"fabric.report_definition", "fabric.semantic_model_definition"}:
        return "metadata-acquisition/definitions"
    if source_id in {"powerbi.workspace_scanner", "powerbi.modified_workspaces", "powerbi.admin_reports", "powerbi.admin_datasets"}:
        return "metadata-acquisition"
    if source_id.startswith("supplementary.") or source_id.startswith("telemetry.") or source_id.startswith("export."):
        return "operational-evidence/supplementary"
    return "operational-evidence"
