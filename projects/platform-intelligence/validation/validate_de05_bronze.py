"""Independently validate persisted Bronze evidence and repository samples."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def main(argv=None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    root = Path(args[0]).resolve()
    runtime = Path(args[1]).resolve()
    samples = Path(args[2]).resolve()
    output = Path(args[3]).resolve()
    failures = []
    payload_root = runtime / "bronze-v2" / "restricted" / "fictional-kinfield" / "payloads" / "sha256"
    observation_root = runtime / "bronze-v2" / "observations"
    payloads = {}
    if payload_root.is_dir():
        for path in payload_root.rglob("*"):
            if path.is_file() and len(path.name) == 64:
                digest = sha256_bytes(path.read_bytes())
                payloads[path.name] = {"length": path.stat().st_size, "digest_matches_name": digest == path.name}
                if digest != path.name:
                    failures.append(f"payload digest mismatch: {path.name}")
    observations = []
    if observation_root.is_dir():
        for path in sorted(observation_root.glob("*.json")):
            observations.append(json.loads(path.read_text(encoding="utf-8")))
    missing = []
    length_mismatches = []
    for observation in observations:
        payload_id = (observation.get("response") or {}).get("payload_id")
        if not payload_id:
            continue
        stored = payloads.get(payload_id)
        if stored is None:
            missing.append(observation.get("observation_id"))
            continue
        expected_length = (observation.get("response") or {}).get("payload_length")
        if expected_length is not None and stored["length"] != expected_length:
            length_mismatches.append(observation.get("observation_id"))
    if missing:
        failures.append(f"missing payloads: {len(missing)}")
    if length_mismatches:
        failures.append(f"payload length mismatches: {len(length_mismatches)}")

    index_path = samples / "source-index.csv"
    sample_failures = []
    checked_samples = 0
    with index_path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row.get("acquisition_outcome") == "not_sampled":
                continue
            sample_name = row.get("sample_filename") or ""
            checksum = row.get("checksum") or ""
            classification = row.get("classification") or ""
            if not sample_name:
                continue
            sample_path = samples / sample_name
            if not sample_path.is_file():
                sample_failures.append(f"missing sample {sample_name}")
                continue
            checked_samples += 1
            if classification == "original" and checksum:
                actual = sha256_bytes(sample_path.read_bytes())
                if actual != checksum:
                    sample_failures.append(f"checksum mismatch {sample_name}")
            observation_name = row.get("observation_filename") or ""
            if observation_name and not (samples / observation_name).is_file():
                sample_failures.append(f"missing observation {observation_name}")
    failures.extend(sample_failures)

    unique_payloads = len(payloads)
    payload_refs = [((item.get("response") or {}).get("payload_id")) for item in observations if (item.get("response") or {}).get("payload_id")]
    result = {
        "ok": not failures,
        "failures": failures,
        "runtime_observations": len(observations),
        "runtime_unique_payloads": unique_payloads,
        "runtime_payload_references": len(payload_refs),
        "runtime_duplicate_references": max(0, len(payload_refs) - len(set(payload_refs))),
        "missing_payload_observations": missing,
        "checked_samples": checked_samples,
        "sample_failures": sample_failures,
        "independent_hash": "hashlib.sha256",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"ok": result["ok"], "observations": result["runtime_observations"], "samples": checked_samples, "failures": failures}, sort_keys=True))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
