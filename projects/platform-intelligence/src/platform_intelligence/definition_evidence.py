"""Shared preservation, inspection, and fingerprinting for definition evidence."""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path, PurePosixPath, PureWindowsPath

MAX_PART_BYTES = 5_000_000
TMDL_ROOTS = ("table", "model", "database", "relationship", "role", "expression", "cultureInfo", "perspective", "ref")


class DefinitionInspectionError(Exception):
    """Decoded inspection failed. The original evidence remains authoritative."""


def response_checksum(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def unsafe_part_path(path: str) -> str | None:
    if not isinstance(path, str) or not path:
        return "empty"
    if path.startswith("/") or path.startswith("\\"):
        return "absolute"
    if path.startswith("\\\\") or path.startswith("//"):
        return "unc"
    windows = PureWindowsPath(path)
    if windows.drive:
        return "drive"
    posix = PurePosixPath(path.replace("\\", "/"))
    if posix.is_absolute() or ".." in posix.parts:
        return "traversal"
    return None


def decode_part(part: dict) -> dict:
    path = part.get("path")
    payload_type = part.get("payloadType")
    payload = part.get("payload")
    result = {
        "path": path,
        "payloadType": payload_type,
        "unsafe_path": unsafe_part_path(path) if isinstance(path, str) else "invalid",
        "decoded": False,
        "json": None,
        "text": None,
        "byte_length": None,
        "limitation": None,
    }
    if result["unsafe_path"]:
        result["limitation"] = f"unsafe_path:{result['unsafe_path']}"
        return result
    if payload_type != "InlineBase64":
        result["limitation"] = "unsupported_payload_type"
        return result
    if not isinstance(payload, str):
        result["limitation"] = "missing_payload"
        return result
    try:
        raw = base64.b64decode(payload, validate=True)
    except Exception:
        result["limitation"] = "invalid_base64"
        return result
    if len(raw) > MAX_PART_BYTES:
        result["limitation"] = "oversized_payload"
        return result
    result["decoded"] = True
    result["byte_length"] = len(raw)
    result["sha256"] = hashlib.sha256(raw).hexdigest()
    try:
        text = raw.decode("utf-8")
    except Exception:
        result["limitation"] = "unsupported_encoding"
        return result
    result["text"] = text
    try:
        result["json"] = json.loads(text)
    except Exception:
        if str(path).endswith(".tmdl") and not any(line.strip().startswith(token) for line in text.splitlines() for token in TMDL_ROOTS):
            result["limitation"] = "malformed_tmdl"
        elif str(path).endswith(".json") or str(path).endswith(".bim"):
            result["limitation"] = "malformed_json"
    return result


def inspect_definition(payload: dict) -> dict:
    definition = payload.get("definition") if isinstance(payload, dict) else None
    if not isinstance(definition, dict):
        return {"status": "incomplete", "parts": [], "format": None, "limitations": ["missing_definition"]}
    parts = definition.get("parts")
    if not isinstance(parts, list):
        return {"status": "incomplete", "parts": [], "format": definition.get("format"), "limitations": ["missing_parts"]}
    inspected = []
    seen = set()
    limitations = []
    for part in parts:
        if not isinstance(part, dict):
            limitations.append("invalid_part")
            continue
        item = decode_part(part)
        path = item.get("path")
        if path in seen:
            item["limitation"] = "duplicate_path"
            limitations.append("duplicate_path")
        seen.add(path)
        if item.get("limitation"):
            limitations.append(item["limitation"])
        inspected.append(item)
    status = "complete" if inspected and not limitations else "partial"
    return {
        "status": status,
        "format": definition.get("format"),
        "parts": inspected,
        "limitations": limitations,
        "note": "Decoded inspection is not the original encoded evidence and is not a Silver parser.",
    }


def content_fingerprint(payload: dict) -> dict:
    inspection = inspect_definition(payload)
    material = {"format": inspection.get("format"), "parts": []}
    limitations = list(inspection.get("limitations") or [])
    for part in inspection.get("parts") or []:
        entry = {"path": part.get("path"), "payloadType": part.get("payloadType")}
        if part.get("decoded") and not part.get("limitation"):
            entry["decoded_sha256"] = part.get("sha256")
        elif part.get("decoded") and part.get("limitation") in {"malformed_tmdl", "malformed_json"}:
            entry["decoded_sha256"] = part.get("sha256")
            entry["limitation"] = part.get("limitation")
        else:
            entry["undecoded"] = True
            limitations.append(part.get("limitation") or "undecoded_part")
        material["parts"].append(entry)
    material["parts"] = sorted(material["parts"], key=lambda item: str(item.get("path")))
    digest = hashlib.sha256(json.dumps(material, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return {
        "fingerprint": digest,
        "limitations": limitations,
        "participants": ["returned format", "part paths", "payload types", "decoded part bytes when valid"],
        "excluded": ["JSON envelope property order", "Base64 representation differences", "operation identifiers", "timestamps", "response headers"],
    }


def write_inspection(runtime_root: Path, resource_id: str, inspection: dict, *, folder_name: str = "report-definitions") -> str:
    folder = runtime_root / "inspection" / folder_name
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{resource_id}.json"
    sanitized = {
        "label": "decoded_inspection",
        "original_evidence_required": True,
        "resource_id": resource_id,
        "format": inspection.get("format"),
        "status": inspection.get("status"),
        "parts": [
            {
                "path": part.get("path"),
                "payloadType": part.get("payloadType"),
                "decoded": part.get("decoded"),
                "limitation": part.get("limitation"),
                "sha256": part.get("sha256"),
            }
            for part in inspection.get("parts") or []
        ],
    }
    path.write_text(json.dumps(sanitized, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return str(path)


def safe_extract_part(inspection_root: Path, part_path: str, content: bytes) -> Path:
    reason = unsafe_part_path(part_path)
    if reason:
        raise DefinitionInspectionError(f"Definition part path is unsafe: {reason}")
    target = (inspection_root / part_path).resolve()
    root = inspection_root.resolve()
    if root not in target.parents and target != root:
        raise DefinitionInspectionError("Definition part path escaped the inspection location.")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    return target
