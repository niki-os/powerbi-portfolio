"""Bronze evidence layer coordinating payloads, observations, and manifests."""

from __future__ import annotations

import json
from pathlib import Path

from platform_intelligence.bronze_observations import build_observation
from platform_intelligence.bronze_storage import (
    DEFAULT_BOUNDARY,
    EVIDENCE_CONTRACT_VERSION,
    MANIFEST_CONTRACT_VERSION,
    LocalEvidenceStore,
    sha256_bytes,
)
from platform_intelligence.definition_evidence import content_fingerprint


def _page_completeness(status_code: int | None) -> str | None:
    if status_code is None:
        return None
    if status_code == 202:
        return "pending"
    if status_code in {401, 403}:
        return "unauthorized"
    if status_code == 404:
        return "unavailable"
    if status_code >= 400:
        return "failed"
    if status_code < 400:
        return "complete"
    return None


class BronzeEvidenceLayer:
    def __init__(self, runtime_root: Path, *, boundary: str = DEFAULT_BOUNDARY):
        self.runtime_root = runtime_root
        self.boundary = boundary
        self.store = LocalEvidenceStore(runtime_root)

    def persist_payload(
        self,
        *,
        source_id: str,
        period: str,
        run_id: str,
        sequence: int,
        body: bytes,
        metadata: dict,
        status_code: int | None,
        resource_id: str = "",
        completeness: str | None = None,
    ) -> dict:
        payload_ref = self.store.put_payload(body, boundary=self.boundary)
        definition_format = None
        fingerprint = None
        try:
            decoded = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            decoded = None
        if isinstance(decoded, dict) and isinstance(decoded.get("definition"), dict):
            definition_format = decoded["definition"].get("format")
            fingerprint = content_fingerprint(decoded).get("fingerprint")
        observation = build_observation(
            run_id=run_id,
            source_id=source_id,
            sequence=sequence,
            body=body,
            metadata={**metadata, "period": period},
            payload_ref=payload_ref,
            status_code=status_code,
            completeness=completeness or metadata.get("completeness") or _page_completeness(status_code),
            resource_id=resource_id or metadata.get("resource_id") or metadata.get("report_id") or metadata.get("semantic_model_id") or "",
            definition_format=definition_format,
            definition_fingerprint=fingerprint,
            origin=metadata.get("evidence_origin") or metadata.get("origin"),
            request=metadata.get("request_context"),
            response_headers=metadata.get("response_headers"),
        )
        self.store.put_observation(observation)
        return {"payload": payload_ref, "observation": observation}

    def persist_outcome(self, observation: dict) -> str:
        return self.store.put_observation(observation)

    def write_run_manifest(self, run_id: str, payload: dict) -> str:
        record = {
            "contract_version": MANIFEST_CONTRACT_VERSION,
            "evidence_contract_version": EVIDENCE_CONTRACT_VERSION,
            "immutable": True,
            **payload,
        }
        return self.store.put_manifest("runs", run_id, record)

    def verify(self) -> dict:
        observations = self.store.list_observations()
        missing = []
        corrupt = []
        verified = 0
        for observation in observations:
            payload_id = (observation.get("response") or {}).get("payload_id")
            if not payload_id:
                continue
            result = self.store.verify_payload(payload_id, boundary=self.boundary)
            if result["status"] == "missing":
                missing.append({"observation_id": observation["observation_id"], "payload_id": payload_id})
            elif result["status"] == "corrupt":
                corrupt.append({"observation_id": observation["observation_id"], "payload_id": payload_id})
            else:
                verified += 1
        orphans = []
        referenced = {(item.get("response") or {}).get("payload_id") for item in observations}
        for payload_id in self.store.list_payloads(self.boundary):
            if payload_id not in referenced:
                orphans.append(payload_id)
        return {
            "ok": not missing and not corrupt,
            "observations": len(observations),
            "verified_payload_references": verified,
            "missing": missing,
            "corrupt": corrupt,
            "unreferenced_payloads": orphans,
            "note": "Unreferenced payloads are reported and are not deleted.",
        }

    def storage_statistics(self) -> dict:
        observations = self.store.list_observations()
        payload_ids = []
        logical_bytes = 0
        for observation in observations:
            payload_id = (observation.get("response") or {}).get("payload_id")
            length = (observation.get("response") or {}).get("payload_length") or 0
            if payload_id:
                payload_ids.append(payload_id)
                logical_bytes += int(length)
        unique = sorted(set(payload_ids))
        unique_bytes = 0
        for payload_id in unique:
            unique_bytes += len(self.store.get_payload(payload_id, boundary=self.boundary))
        observation_bytes = 0
        if self.store.observation_root.is_dir():
            observation_bytes = sum(path.stat().st_size for path in self.store.observation_root.glob("*.json"))
        manifest_bytes = 0
        if self.store.manifest_root.is_dir():
            manifest_bytes = sum(path.stat().st_size for path in self.store.manifest_root.rglob("*.json"))
        payload_bytes = 0
        payload_root = self.store.restricted_root / self.boundary / "payloads"
        if payload_root.is_dir():
            payload_bytes = sum(path.stat().st_size for path in payload_root.rglob("*") if path.is_file())
        physical = 0
        if self.store.root.is_dir():
            physical = sum(path.stat().st_size for path in self.store.root.rglob("*") if path.is_file())
        duplicate_refs = max(0, len(payload_ids) - len(unique))
        dedup = 0.0 if logical_bytes == 0 else round(100.0 * (1 - (unique_bytes / logical_bytes)), 2)
        return {
            "logical_observations": len(observations),
            "payload_references": len(payload_ids),
            "unique_payloads": len(unique),
            "duplicate_payload_references": duplicate_refs,
            "logical_payload_bytes": logical_bytes,
            "unique_payload_bytes": unique_bytes,
            "observation_bytes": observation_bytes,
            "manifest_bytes": manifest_bytes,
            "stored_payload_bytes": payload_bytes,
            "physical_storage_bytes": physical,
            "payload_deduplication_percent": dedup,
        }

    def select(self, *, cutoff: str | None = None, source_id: str | None = None, resource_id: str | None = None, run_id: str | None = None) -> dict:
        selected = []
        for observation in self.store.list_observations():
            if source_id and observation.get("source_id") != source_id:
                continue
            if resource_id and observation.get("resource_id") != resource_id:
                continue
            if run_id and observation.get("run_id") != run_id:
                continue
            available = (observation.get("timing") or {}).get("evidence_availability_time")
            if cutoff and available and available > cutoff:
                continue
            payload_id = (observation.get("response") or {}).get("payload_id")
            if payload_id:
                self.store.verify_payload(payload_id, boundary=self.boundary)
            selected.append(observation)
        selected.sort(key=lambda item: ((item.get("timing") or {}).get("evidence_availability_time") or "", item["observation_id"]))
        manifest = {
            "contract_version": MANIFEST_CONTRACT_VERSION,
            "selection": {
                "cutoff": cutoff,
                "source_id": source_id,
                "resource_id": resource_id,
                "run_id": run_id,
            },
            "observation_ids": [item["observation_id"] for item in selected],
            "count": len(selected),
            "microsoft_endpoints_contacted": False,
            "original_evidence_modified": False,
        }
        selection_id = sha256_bytes(json.dumps(manifest["selection"], sort_keys=True).encode("utf-8"))[:16]
        self.store.put_manifest("replay", selection_id, manifest)
        return {"selection_id": selection_id, "manifest": manifest, "observations": selected}
