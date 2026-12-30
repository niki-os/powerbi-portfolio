"""Derived definition inspection artifacts. These are not original evidence."""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path

from platform_intelligence.bronze_layer import BronzeEvidenceLayer
from platform_intelligence.definition_evidence import inspect_definition, safe_extract_part, unsafe_part_path


def write_definition_inspection(runtime_root: Path, observation_id: str) -> dict:
    layer = BronzeEvidenceLayer(runtime_root)
    observation = layer.store.get_observation(observation_id)
    payload_id = (observation.get("response") or {}).get("payload_id")
    if not payload_id:
        return {"status": "unavailable", "reason": "Observation has no payload."}
    body = layer.store.get_payload(payload_id)
    payload = json.loads(body.decode("utf-8"))
    inspection = inspect_definition(payload)
    folder = hashlib.sha256(f"{observation.get('source_id')}|{observation.get('resource_id') or observation_id}".encode("utf-8")).hexdigest()[:12]
    inventory = {
        "label": "derived_inspection",
        "decoding_method": "base64-inline",
        "original_observation_id": observation_id,
        "original_payload_id": payload_id,
        "format": inspection.get("format"),
        "status": inspection.get("status"),
        "parts": [],
    }
    root = layer.store.inspection_root / folder
    for part in inspection.get("parts") or []:
        path = part.get("path")
        if unsafe_part_path(path or ""):
            inventory["parts"].append({"path": path, "limitation": "unsafe_path"})
            continue
        raw_part = next((item for item in (payload.get("definition") or {}).get("parts") or [] if item.get("path") == path), None)
        if raw_part and part.get("decoded") and raw_part.get("payloadType") == "InlineBase64":
            content = base64.b64decode(raw_part.get("payload") or "")
            safe_extract_part(root, path, content)
        inventory["parts"].append({"path": path, "payloadType": part.get("payloadType"), "sha256": part.get("sha256"), "decoded": part.get("decoded")})
    layer.store.write_inspection(f"{folder}/inventory.json", (json.dumps(inventory, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return inventory
