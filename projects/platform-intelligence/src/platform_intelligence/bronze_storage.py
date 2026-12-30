"""Portable Bronze storage interface and local filesystem backend."""

from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
from pathlib import Path
from typing import Protocol

from platform_intelligence.bronze_errors import BronzeIntegrityError

EVIDENCE_CONTRACT_VERSION = "bronze-evidence-1"
OBSERVATION_CONTRACT_VERSION = "bronze-observation-1"
MANIFEST_CONTRACT_VERSION = "bronze-manifest-1"
DEFAULT_BOUNDARY = "fictional-kinfield"


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def atomic_write_bytes(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.parent / f"{uuid.uuid4().hex[:12]}.tmp"
    temporary.write_bytes(payload)
    last_error = None
    for _ in range(8):
        try:
            os.replace(temporary, path)
            return
        except OSError as exc:
            last_error = exc
            if path.is_file():
                existing = path.read_bytes()
                temporary.unlink(missing_ok=True)
                if existing == payload:
                    return
            time.sleep(0.01)
    temporary.unlink(missing_ok=True)
    raise last_error


def atomic_write_json(path: Path, payload: dict) -> None:
    atomic_write_bytes(path, (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8"))


def safe_relative(root: Path, *parts: str) -> Path:
    for part in parts:
        candidate = Path(part)
        if part in {"", ".", ".."} or candidate.is_absolute() or ".." in candidate.parts:
            raise BronzeIntegrityError("Storage path escaped the designated Bronze location.")
    resolved_root = Path(os.path.abspath(root))
    target = Path(os.path.abspath(resolved_root.joinpath(*parts)))
    root_text = os.path.normcase(str(resolved_root))
    target_text = os.path.normcase(str(target))
    if target_text != root_text and not target_text.startswith(root_text + os.sep):
        raise BronzeIntegrityError("Storage path escaped the designated Bronze location.")
    return target


class EvidenceStore(Protocol):
    def put_payload(self, payload: bytes, *, boundary: str = DEFAULT_BOUNDARY) -> dict: ...
    def get_payload(self, payload_id: str, *, boundary: str = DEFAULT_BOUNDARY) -> bytes: ...
    def payload_exists(self, payload_id: str, *, boundary: str = DEFAULT_BOUNDARY) -> bool: ...
    def verify_payload(self, payload_id: str, *, boundary: str = DEFAULT_BOUNDARY) -> dict: ...
    def put_observation(self, observation: dict) -> str: ...
    def get_observation(self, observation_id: str) -> dict: ...
    def list_observations(self) -> list[dict]: ...
    def put_manifest(self, kind: str, identifier: str, payload: dict) -> str: ...
    def get_manifest(self, kind: str, identifier: str) -> dict: ...


class LocalEvidenceStore:
    """Local filesystem backend. This is not an enterprise object-store transaction."""

    def __init__(self, runtime_root: Path):
        self.runtime_root = runtime_root
        self.root = runtime_root / "bronze-v2"
        self.restricted_root = self.root / "restricted"
        self.observation_root = self.root / "observations"
        self.manifest_root = self.root / "manifests"
        self.inspection_root = self.root / "inspection"
        self.state_root = self.root / "state"

    def payload_path(self, payload_id: str, boundary: str = DEFAULT_BOUNDARY) -> Path:
        if not payload_id or any(char not in "0123456789abcdef" for char in payload_id) or len(payload_id) != 64:
            raise BronzeIntegrityError("Payload identity is not a SHA-256 digest.")
        return safe_relative(self.restricted_root, boundary, "payloads", "sha256", payload_id[:2], payload_id[2:4], payload_id)

    def put_payload(self, payload: bytes, *, boundary: str = DEFAULT_BOUNDARY) -> dict:
        payload_id = sha256_bytes(payload)
        path = self.payload_path(payload_id, boundary)
        if path.is_file():
            existing = None
            for _ in range(8):
                try:
                    existing = path.read_bytes()
                    break
                except OSError:
                    time.sleep(0.01)
            if existing is None:
                raise BronzeIntegrityError(f"Existing payload {payload_id} could not be read for integrity verification.")
            if sha256_bytes(existing) != payload_id or existing != payload:
                raise BronzeIntegrityError(f"Existing payload {payload_id} failed integrity verification.")
            return {
                "payload_id": payload_id,
                "sha256": payload_id,
                "byte_length": len(payload),
                "boundary": boundary,
                "deduplicated": True,
                "reference": f"payload:sha256:{payload_id}",
            }
        try:
            atomic_write_bytes(path, payload)
        except OSError:
            if not path.is_file():
                raise
        written = None
        last_error = None
        for _ in range(8):
            try:
                written = path.read_bytes()
                break
            except OSError as exc:
                last_error = exc
                time.sleep(0.01)
        if written is None:
            raise BronzeIntegrityError(f"Payload {payload_id} could not be verified after write.") from last_error
        if written != payload or sha256_bytes(written) != payload_id:
            raise BronzeIntegrityError(f"Payload {payload_id} failed verification after write.")
        return {
            "payload_id": payload_id,
            "sha256": payload_id,
            "byte_length": len(payload),
            "boundary": boundary,
            "deduplicated": False,
            "reference": f"payload:sha256:{payload_id}",
        }

    def get_payload(self, payload_id: str, *, boundary: str = DEFAULT_BOUNDARY) -> bytes:
        path = self.payload_path(payload_id, boundary)
        if not path.is_file():
            raise BronzeIntegrityError(f"Payload {payload_id} is missing.")
        payload = path.read_bytes()
        if sha256_bytes(payload) != payload_id:
            raise BronzeIntegrityError(f"Payload {payload_id} is corrupt.")
        return payload

    def payload_exists(self, payload_id: str, *, boundary: str = DEFAULT_BOUNDARY) -> bool:
        return self.payload_path(payload_id, boundary).is_file()

    def verify_payload(self, payload_id: str, *, boundary: str = DEFAULT_BOUNDARY) -> dict:
        path = self.payload_path(payload_id, boundary)
        if not path.is_file():
            return {"payload_id": payload_id, "status": "missing", "ok": False}
        payload = path.read_bytes()
        digest = sha256_bytes(payload)
        if digest != payload_id:
            return {"payload_id": payload_id, "status": "corrupt", "ok": False, "actual_sha256": digest, "byte_length": len(payload)}
        return {"payload_id": payload_id, "status": "verified", "ok": True, "byte_length": len(payload)}

    def put_observation(self, observation: dict) -> str:
        observation_id = observation["observation_id"]
        path = safe_relative(self.observation_root, f"{observation_id}.json")
        if path.is_file():
            existing = json.loads(path.read_text(encoding="utf-8"))
            if existing != observation:
                raise BronzeIntegrityError(f"Observation {observation_id} already exists with different content.")
            return observation_id
        atomic_write_json(path, observation)
        return observation_id

    def get_observation(self, observation_id: str) -> dict:
        path = safe_relative(self.observation_root, f"{observation_id}.json")
        if not path.is_file():
            raise BronzeIntegrityError(f"Observation {observation_id} is missing.")
        return json.loads(path.read_text(encoding="utf-8"))

    def list_observations(self) -> list[dict]:
        if not self.observation_root.is_dir():
            return []
        observations = []
        for path in sorted(self.observation_root.glob("*.json")):
            observations.append(json.loads(path.read_text(encoding="utf-8")))
        return observations

    def put_manifest(self, kind: str, identifier: str, payload: dict) -> str:
        path = safe_relative(self.manifest_root, kind, f"{identifier}.json")
        atomic_write_json(path, payload)
        return f"manifests/{kind}/{identifier}.json"

    def get_manifest(self, kind: str, identifier: str) -> dict:
        path = safe_relative(self.manifest_root, kind, f"{identifier}.json")
        if not path.is_file():
            raise BronzeIntegrityError(f"Manifest {kind}/{identifier} is missing.")
        return json.loads(path.read_text(encoding="utf-8"))

    def write_inspection(self, relative: str, payload: bytes) -> str:
        path = safe_relative(self.inspection_root, *Path(relative).parts)
        atomic_write_bytes(path, payload)
        return f"inspection/{relative.replace(chr(92), '/')}"

    def list_payloads(self, boundary: str = DEFAULT_BOUNDARY) -> list[str]:
        root = self.restricted_root / boundary / "payloads" / "sha256"
        if not root.is_dir():
            return []
        return sorted(path.name for path in root.rglob("*") if path.is_file() and len(path.name) == 64 and not path.name.endswith(".tmp"))

    def recover_incomplete_writes(self) -> list[str]:
        recovered = []
        if not self.root.is_dir():
            return recovered
        for path in self.root.rglob("*.tmp"):
            path.unlink()
            recovered.append(str(path))
        return recovered
