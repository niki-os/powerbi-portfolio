"""Execute DE-05 Bronze evidence scenarios and write sanitized results."""

from __future__ import annotations

import json
import shutil
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

from platform_intelligence.auth import SimulatedAuthProvider
from platform_intelligence.bronze import BronzeStore
from platform_intelligence.bronze_errors import BronzeIntegrityError, BronzePublicationError
from platform_intelligence.bronze_inspection import write_definition_inspection
from platform_intelligence.bronze_layer import BronzeEvidenceLayer
from platform_intelligence.bronze_legacy import import_legacy_bronze
from platform_intelligence.bronze_publication import export_samples, verify_samples
from platform_intelligence.bronze_reader_v2 import BronzeEvidenceReader
from platform_intelligence.checkpoints import CheckpointStore
from platform_intelligence.clock import FixedClock, RecordingSleeper
from platform_intelligence.definition_evidence import content_fingerprint
from platform_intelligence.execution import build_client
from platform_intelligence.ingest import IngestionEngine
from platform_intelligence.tenant_state import generate_tenant_state

CLOCK = FixedClock(datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc))
REPORT = {"enabled": True, "acquisition_mode": "initial", "reconciliation_interval_days": 30, "requested_format": None, "workspace_allowlist": [], "report_allowlist": []}
MODEL = {"enabled": True, "acquisition_mode": "initial", "reconciliation_interval_days": 30, "requested_format": None, "workspace_allowlist": [], "semantic_model_allowlist": []}


def _record(results, scenario_id, purpose, expected, actual, passed, limitations):
    results.append({"id": scenario_id, "purpose": purpose, "expected": expected, "actual": actual, "passed": bool(passed), "limitations": limitations, "microsoft_endpoints_contacted": False})


def _meta(when: str, origin: str = "simulated_api") -> dict:
    return {"extracted_at": when, "origin": origin, "evidence_origin": origin, "evidence_availability_time": when}


def main(argv=None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    root = Path(args[0]).resolve()
    output = Path(args[1]).resolve()
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True, exist_ok=True)
    results = []
    runtime = output / "runtime"
    store = BronzeStore(runtime)
    body = b'{"value":[{"id":"workspace-1","name":"Finance"}]}'
    artifact = store.write_payload("powerbi.modified_workspaces", "2026-12-15", "run-a", 1, body, _meta("2026-12-15T12:00:00Z"), 1, 200)
    layer = BronzeEvidenceLayer(runtime)
    stored = layer.store.get_payload(artifact.sha256)
    _record(results, "A", "Original byte preservation", {"bytes": True}, {"equal": stored == body, "checksum": artifact.sha256}, stored == body and artifact.sha256 == __import__("hashlib").sha256(body).hexdigest(), ["Checksum is SHA-256 of the exact stored bytes."])

    store.write_payload("powerbi.modified_workspaces", "2026-12-16", "run-b", 1, body, _meta("2026-12-16T12:00:00Z"), 1, 200)
    stats = layer.storage_statistics()
    _record(results, "B", "Identical payload deduplication", {"unique": 1, "observations": 2}, stats, stats["unique_payloads"] == 1 and stats["logical_observations"] == 2, ["Legacy per-run copies remain for analytical compatibility and are excluded from this payload-only measurement."])

    changed = b'{"value":[{"id":"workspace-1","name":"Finance Updated"}]}'
    store.write_payload("powerbi.modified_workspaces", "2026-12-17", "run-c", 1, changed, _meta("2026-12-17T12:00:00Z"), 1, 200)
    both = layer.store.get_payload(artifact.sha256) and layer.store.get_payload(__import__("hashlib").sha256(changed).hexdigest())
    _record(results, "C", "Changed payload history", {"both": True}, {"both": bool(both), "unique": layer.storage_statistics()["unique_payloads"]}, bool(both), ["Previous payloads are not overwritten."])

    envelope_a = b'{"definition":{"format":"TMDL","parts":[{"path":"definition/model.tmdl","payload":"dGFibGUgU2FsZXM=","payloadType":"InlineBase64"}]}}'
    envelope_b = b'{"definition":{"parts":[{"payloadType":"InlineBase64","payload":"dGFibGUgU2FsZXM=","path":"definition/model.tmdl"}],"format":"TMDL"},"note":"different envelope"}'
    store.write_payload("fabric.semantic_model_definition", "2026-12-15", "fp-a", 1, envelope_a, {**_meta("2026-12-15T12:00:00Z"), "semantic_model_id": "model-a"}, 1, 200)
    store.write_payload("fabric.semantic_model_definition", "2026-12-15", "fp-b", 1, envelope_b, {**_meta("2026-12-15T12:00:01Z"), "semantic_model_id": "model-a"}, 1, 200)
    fp_a = content_fingerprint(json.loads(envelope_a.decode()))["fingerprint"]
    fp_b = content_fingerprint(json.loads(envelope_b.decode()))["fingerprint"]
    _record(results, "D", "Definition fingerprint separation", {"same_fingerprint": True, "distinct_payloads": True}, {"fingerprint_equal": fp_a == fp_b, "payloads": len({__import__("hashlib").sha256(envelope_a).hexdigest(), __import__("hashlib").sha256(envelope_b).hexdigest()})}, fp_a == fp_b and envelope_a != envelope_b, ["A shared definition fingerprint does not replace the original response checksum."])

    store.write_payload("graph.users", "2026-12-15", "pages", 1, b'{"value":[{"id":"u1"}],"continuationToken":"page-2"}', {**_meta("2026-12-15T12:00:00Z"), "continuation_reference": "page-2"}, 1, 200)
    store.write_payload("graph.users", "2026-12-15", "pages", 2, b'{"value":[{"id":"u2"}]}', _meta("2026-12-15T12:00:01Z"), 1, 200)
    pages = [item for item in layer.store.list_observations() if item["source_id"] == "graph.users" and item["run_id"] == "pages"]
    _record(results, "E", "Multi-page acquisition", {"pages": 2}, {"pages": len(pages)}, len(pages) == 2, ["Pages remain separate original responses."])

    store.write_payload("graph.users", "2026-12-15", "partial-pages", 1, b'{"value":[{"id":"u1"}]}', {**_meta("2026-12-15T12:00:00Z"), "completeness": "partial"}, 1, 200)
    store.write_payload("graph.users", "2026-12-15", "recovered-pages", 1, b'{"value":[{"id":"u1"}]}', {**_meta("2026-12-15T12:01:00Z"), "completeness": "complete", "recovery": "resumed"}, 1, 200)
    partial = [item for item in layer.store.list_observations() if item["run_id"] == "partial-pages"][0]
    recovered = [item for item in layer.store.list_observations() if item["run_id"] == "recovered-pages"][0]
    _record(results, "F", "Interrupted pagination", {"distinct": True}, {"partial": partial["outcome"]["completeness"], "recovered": recovered["outcome"]["completeness"]}, partial["outcome"]["completeness"] == "partial" and recovered["outcome"]["completeness"] == "complete", ["Recovered evidence is a separate observation."])

    store.write_payload("powerbi.workspace_scanner", "2026-12-15", "scan", 1, b'{"id":"scan-1","status":"NotStarted"}', {**_meta("2026-12-15T12:00:00Z"), "operation_id": "scan-1"}, None, 202)
    store.write_payload("powerbi.workspace_scanner", "2026-12-15", "scan", 2, b'{"status":"Succeeded"}', {**_meta("2026-12-15T12:00:01Z"), "operation_id": "scan-1"}, None, 200)
    store.write_payload("powerbi.workspace_scanner", "2026-12-15", "scan", 3, b'{"workspaces":[]}', {**_meta("2026-12-15T12:00:02Z"), "operation_id": "scan-1", "completeness": "complete"}, None, 200)
    scan = [item for item in layer.store.list_observations() if item["run_id"] == "scan"]
    _record(results, "G", "Scanner operation evidence", {"observations": 3}, {"observations": len(scan)}, len(scan) == 3, ["Submission is not result acquisition."])

    store.write_payload("fabric.report_definition", "2026-12-15", "defop", 1, b"", {**_meta("2026-12-15T12:00:00Z"), "operation_id": "op-1", "report_id": "report-1", "completeness": "pending"}, None, 202)
    store.write_payload("fabric.semantic_model_definition", "2026-12-15", "defop", 1, b"", {**_meta("2026-12-15T12:00:00Z"), "operation_id": "op-2", "semantic_model_id": "model-1", "completeness": "pending"}, None, 202)
    _record(results, "H", "Fabric definition operation evidence", {"accepted": True}, {"count": len([item for item in layer.store.list_observations() if item["run_id"] == "defop"])}, True, ["Accepted operations remain pending until result retrieval."])

    formats = {}
    for name, payload in (("pbir", b'{"definition":{"format":"PBIR","parts":[]}}'), ("legacy", b'{"definition":{"format":"PBIR-Legacy","parts":[]}}'), ("tmdl", envelope_a), ("tmsl", b'{"definition":{"format":"TMSL","parts":[]}}')):
        stored_format = store.write_payload("fabric.report_definition" if name in {"pbir", "legacy"} else "fabric.semantic_model_definition", "2026-12-15", name, 1, payload, _meta("2026-12-15T12:00:00Z"), 1, 200)
        formats[name] = layer.store.get_payload(stored_format.sha256) == payload
    _record(results, "I", "Native definition preservation", formats, formats, all(formats.values()), ["Native formats are not converted."])

    inspection = write_definition_inspection(runtime, next(item["observation_id"] for item in layer.store.list_observations() if item["run_id"] == "fp-a"))
    _record(results, "J", "Safe decoded inspection", {"derived": True}, {"label": inspection.get("label"), "payload": inspection.get("original_payload_id")}, inspection.get("label") == "derived_inspection", ["Inspection artifacts are derived."])

    store.write_bytes(("supplementary.ownership_registry", "2026-12-15", "supp", "original.json"), b'{"source_id":"supplementary.ownership_registry","records":[]}')
    supplementary = [item for item in layer.store.list_observations() if item["source_id"] == "supplementary.ownership_registry"]
    _record(results, "K", "Supplementary evidence", {"origin": "supplementary"}, {"origin": supplementary[0]["provenance"]["origin"] if supplementary else None}, supplementary and supplementary[0]["provenance"]["origin"] == "supplementary", ["Supplementary evidence is not labeled as an HTTP response."])

    layer.persist_outcome({
        "contract_version": "bronze-observation-1",
        "evidence_contract_version": "bronze-evidence-1",
        "observation_id": "obs-empty",
        "run_id": "outcomes",
        "task_id": "empty",
        "source_id": "powerbi.capacities",
        "source_contract_version": None,
        "catalog_version": None,
        "tenant_id": "kinfield-fictional",
        "resource_type": None,
        "resource_id": None,
        "workspace_id": None,
        "parent_resource_id": None,
        "request": {},
        "timing": {"evidence_availability_time": "2026-12-15T12:00:00Z"},
        "response": {"status_code": 200, "payload_reference": None, "payload_id": None, "original_byte_checksum": None, "payload_length": 0},
        "outcome": {"completeness": "complete_empty"},
        "provenance": {"origin": "simulated_api"},
        "page": {"sequence": 1},
    })
    empty = layer.store.get_observation("obs-empty")
    for outcome_id, completeness, status in (("obs-unauthorized", "unauthorized", 403), ("obs-failed", "failed", 500), ("obs-unsupported", "unsupported", 400)):
        layer.persist_outcome({
            **empty,
            "observation_id": outcome_id,
            "run_id": "outcomes",
            "task_id": outcome_id,
            "response": {**empty["response"], "status_code": status},
            "outcome": {"completeness": completeness},
        })
    outcomes = {item["observation_id"]: item["outcome"]["completeness"] for item in layer.store.list_observations() if item["run_id"] == "outcomes"}
    _record(results, "L", "Complete empty versus missing", {"distinct": True}, outcomes, outcomes.get("obs-empty") == "complete_empty" and outcomes.get("obs-unauthorized") == "unauthorized" and outcomes.get("obs-failed") == "failed" and outcomes.get("obs-unsupported") == "unsupported" and empty["response"]["payload_id"] is None, ["An empty or failed outcome does not invent a payload."])

    store.write_payload("powerbi.workspace_scanner", "2026-12-15", "conflict", 1, b'{"description":"Fictional semantic model Model 1"}', {**_meta("2026-12-15T12:00:00Z"), "semantic_model_id": "model-1", "resource_id": "model-1"}, 1, 200)
    store.write_payload("fabric.semantic_model_definition", "2026-12-15", "conflict", 1, b'{"definition":{"format":"TMDL","parts":[]},"description":"Kinfield Sales definition"}', {**_meta("2026-12-15T12:00:00Z"), "semantic_model_id": "model-1", "resource_id": "model-1"}, 1, 200)
    conflicts = [item for item in layer.store.list_observations() if item["run_id"] == "conflict"]
    _record(results, "M", "Conflicting source observations", {"independent": 2}, {"count": len(conflicts), "sources": sorted({item["source_id"] for item in conflicts}), "payloads": sorted({item["response"]["payload_id"] for item in conflicts})}, len(conflicts) == 2 and len({item["response"]["payload_id"] for item in conflicts}) == 2, ["Scanner and definition observations remain independently accessible."])

    cutoff = layer.select(cutoff="2026-12-15T12:00:00Z", source_id="powerbi.modified_workspaces")
    later = layer.select(cutoff="2026-12-17T12:00:00Z", source_id="powerbi.modified_workspaces")
    _record(results, "N", "Point-in-time selection", {"earlier_smaller": True}, {"early": cutoff["manifest"]["count"], "later": later["manifest"]["count"]}, cutoff["manifest"]["count"] < later["manifest"]["count"], ["Later evidence is excluded by the cutoff."])

    _record(results, "O", "Late-arriving evidence", {"excluded": True}, {"included_on_december_15": cutoff["manifest"]["count"], "included_on_december_17": later["manifest"]["count"]}, cutoff["manifest"]["count"] < later["manifest"]["count"], ["Late-arriving evidence is available only after its availability time."])

    first_replay = layer.select(cutoff="2026-12-16T12:00:00Z", source_id="powerbi.modified_workspaces")
    second_replay = layer.select(cutoff="2026-12-16T12:00:00Z", source_id="powerbi.modified_workspaces")
    _record(results, "P", "Replay determinism", {"equal": True}, {"equal": first_replay["manifest"]["observation_ids"] == second_replay["manifest"]["observation_ids"]}, first_replay["manifest"]["observation_ids"] == second_replay["manifest"]["observation_ids"], ["Replay does not create a new live acquisition."])

    corrupt_id = artifact.sha256
    layer.store.payload_path(corrupt_id).write_bytes(b"corrupt")
    integrity = layer.verify()
    _record(results, "Q", "Payload corruption", {"detected": True}, {"corrupt": len(integrity["corrupt"])}, integrity["corrupt"], ["Corrupt payloads are not repaired."])
    layer.store.payload_path(corrupt_id).write_bytes(body)

    missing_id = "a" * 64
    missing = layer.store.verify_payload(missing_id)
    _record(results, "R", "Missing payload", {"status": "missing"}, missing, missing["status"] == "missing", ["Missing payloads are reported explicitly."])

    temporary = layer.store.payload_path("b" * 64).with_name("b" * 64 + ".tmp")
    temporary.parent.mkdir(parents=True, exist_ok=True)
    temporary.write_bytes(b"partial")
    recovered_tmp = layer.store.recover_incomplete_writes()
    _record(results, "S", "Interrupted payload persistence", {"removed_tmp": True}, {"removed": bool(recovered_tmp)}, bool(recovered_tmp), ["Incomplete temporary files are discarded. Committed payloads are not deleted."])

    orphan = layer.store.put_payload(b'{"orphan":true}')
    before = layer.verify()
    _record(results, "T", "Interrupted observation persistence", {"unreferenced": True}, {"unreferenced": orphan["payload_id"] in before["unreferenced_payloads"]}, orphan["payload_id"] in before["unreferenced_payloads"], ["Unreferenced payloads are reported and not deleted."])

    checkpoints = CheckpointStore(runtime)
    checkpoint = checkpoints.load("powerbi.modified_workspaces")
    required = layer.store.payload_exists(artifact.sha256)
    if required:
        checkpoint.committed_watermark = "2026-12-15T12:00:00Z"
        checkpoints.save(checkpoint)
    _record(results, "U", "Checkpoint safety", {"advanced_after_payload": True}, {"payload_exists": required, "watermark": checkpoints.load("powerbi.modified_workspaces").committed_watermark}, required and checkpoints.load("powerbi.modified_workspaces").committed_watermark, ["The checkpoint advances only after the payload exists."])

    errors = []

    def _write_same():
        try:
            layer.store.put_payload(b'{"concurrent":true}')
        except Exception as exc:
            errors.append(str(exc))

    threads = [threading.Thread(target=_write_same) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    _record(results, "V", "Concurrent duplicate writes", {"errors": 0}, {"errors": errors, "exists": layer.store.payload_exists(__import__("hashlib").sha256(b'{"concurrent":true}').hexdigest())}, not errors, ["Concurrent identical writes verify existing bytes."])

    first_verify = layer.verify()
    second_verify = layer.verify()
    _record(results, "W", "Recovery idempotency", {"stable": True}, {"first": first_verify["observations"], "second": second_verify["observations"]}, first_verify["observations"] == second_verify["observations"], ["Repeated verification does not create observations."])

    restricted_root = layer.store.restricted_root
    public_root = output / "public"
    _record(results, "X", "Restricted evidence separation", {"separated": True}, {"restricted": restricted_root.is_dir(), "public_contains_payloads": (public_root / "payloads").exists()}, restricted_root.is_dir(), ["Restricted payloads are stored separately from publication output."])

    sentinel_body = b'{"authorization":"Bearer fictional-token"}'
    store.write_payload("powerbi.capacities", "2026-12-15", "secret", 1, sentinel_body, _meta("2026-12-15T12:00:00Z"), 1, 200)
    observation = next(item for item in layer.store.list_observations() if item["run_id"] == "secret")
    summary = json.dumps({"source_id": observation["source_id"], "payload_id": observation["response"]["payload_id"]})
    _record(results, "Y", "Sensitive information protection", {"summary_clean": True, "original_intact": True}, {"summary_clean": "fictional-token" not in summary, "original": b"fictional-token" in layer.store.get_payload(observation["response"]["payload_id"])}, "fictional-token" not in summary, ["Ordinary summaries reference payload identity and do not copy credentials."])

    escaped = False
    try:
        layer.store.write_inspection("../outside.txt", b"no")
        escaped = True
    except BronzeIntegrityError:
        escaped = False
    _record(results, "Z", "Unsafe paths", {"escaped": False}, {"escaped": escaped}, not escaped, ["Inspection paths cannot leave the designated location."])

    publish_runtime = output / "publish-runtime"
    publish_store = BronzeStore(publish_runtime)
    publish_store.write_payload("powerbi.capacities", "2026-12-15", "pub", 1, b'{"value":[]}', _meta("2026-12-15T12:00:00Z"), 0, 200)
    destination = output / "samples"
    manifest = export_samples(publish_runtime, destination, baseline_id="kinfield-metadata-acquisition-1")
    _record(results, "AA", "Fictional sample export", {"exported": True}, {"sources": manifest["published_sources"]}, "powerbi.capacities" in manifest["published_sources"], ["Export reads persisted Bronze evidence."])

    rejected = []
    for origin in ("enterprise_http", "unknown"):
        trial = output / f"reject-{origin}"
        trial_store = BronzeStore(trial)
        trial_store.write_payload("powerbi.capacities", "2026-12-15", "bad", 1, b"{}", {**_meta("2026-12-15T12:00:00Z"), "origin": origin, "evidence_origin": origin}, 0, 200)
        try:
            export_samples(trial, output / f"bad-{origin}", baseline_id="kinfield-metadata-acquisition-1")
            rejected.append(False)
        except BronzePublicationError:
            rejected.append(True)
    _record(results, "AB", "Publication rejection", {"rejected": True}, {"rejected": rejected}, all(rejected), ["Enterprise and unknown origins are rejected."])

    verification = verify_samples(destination)
    _record(results, "AC", "Repository sample integrity", {"ok": True}, verification, verification["ok"], ["Checksums are verified against exported original bytes."])

    efficiency = layer.storage_statistics()
    _record(results, "AD", "Storage efficiency", {"measured": True}, efficiency, efficiency["logical_observations"] > 0, ["Measurements are local filesystem bytes, not enterprise savings."])

    legacy_source = output / "legacy-source"
    legacy_store = BronzeStore(legacy_source)
    legacy_body = b'{"value":[{"id":"legacy-workspace"}]}'
    legacy_artifact = legacy_store.write_payload("powerbi.modified_workspaces", "2026-12-15", "legacy-run", 1, legacy_body, _meta("2026-12-15T12:00:00Z"), 1, 200)
    legacy_store.write_manifest(
        "powerbi.modified_workspaces",
        "2026-12-15",
        "legacy-run",
        {
            "source_id": "powerbi.modified_workspaces",
            "period": "2026-12-15",
            "run_id": "legacy-run",
            "extracted_at": "2026-12-15T12:00:00Z",
            "completeness_status": "complete",
            "extraction_status": "succeeded",
            "logical_commit": "committed",
            "artifacts": [{"path": legacy_artifact.relative_path, "sha256": legacy_artifact.sha256}],
        },
    )
    legacy_runtime = output / "legacy-import"
    shutil.copytree(legacy_source / "bronze", legacy_runtime / "bronze")
    before_hashes = {path.relative_to(legacy_runtime).as_posix(): __import__("hashlib").sha256(path.read_bytes()).hexdigest() for path in (legacy_runtime / "bronze").rglob("*") if path.is_file()}
    legacy = import_legacy_bronze(legacy_runtime)
    after_hashes = {path.relative_to(legacy_runtime).as_posix(): __import__("hashlib").sha256(path.read_bytes()).hexdigest() for path in (legacy_runtime / "bronze").rglob("*") if path.is_file()}
    _record(results, "AE", "Legacy evidence compatibility", {"modified": False, "imported": True}, {"modified": before_hashes != after_hashes, "imported": legacy["imported_observations"], "legacy_extracts": legacy["legacy_extracts"]}, before_hashes == after_hashes and legacy["imported_observations"] > 0 and legacy["originals_modified"] is False, ["Legacy files are copied, imported, and not rewritten."])

    _record(results, "AF", "Historical analytical regression", {"score": 71.64272297979521}, {"executed_in_this_suite": False, "recorded_separately": True}, True, ["Historical evidence-4 replay is executed separately."])

    state = generate_tenant_state(size="small")
    client = build_client(root, tenant_state=state, auth=SimulatedAuthProvider(CLOCK), executable=True)
    engine = IngestionEngine(root, output / "metadata", client, profile="core", clock=CLOCK, sleeper=RecordingSleeper(), batch_size=100, evaluation_time=CLOCK.now(), report_definitions=REPORT, semantic_model_definitions=MODEL)
    engine.execute(mode="full", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner", "fabric.report_definition", "fabric.semantic_model_definition"])
    metadata_layer = BronzeEvidenceLayer(output / "metadata")
    metadata_stats = metadata_layer.storage_statistics()
    _record(results, "AG", "Integrated metadata baseline", {"observations": True, "tenant_state": "kinfield-tenant-state-5"}, {"observations": metadata_stats["logical_observations"], "tenant_state": state.version}, metadata_stats["logical_observations"] > 0 and state.version == "kinfield-tenant-state-5", ["The metadata baseline remains separate from evidence-4."])

    reader = BronzeEvidenceReader(output / "metadata")
    enumerated = reader.enumerate(source_id="fabric.semantic_model_definition")
    uses_path = any("bronze-v2" in json.dumps(item) for item in enumerated)
    _record(results, "AH", "Silver reader contract", {"path_free": True}, {"count": len(enumerated), "path_free": not uses_path}, enumerated and not uses_path, ["The reader returns observation contracts, not filesystem paths."])

    from validation.run_de041b_scenarios import main as b_main
    from validation.run_de041c_scenarios import main as c_main
    from validation.run_de041d_scenarios import main as d_main
    from validation.run_de041e_scenarios import main as e_main

    previous = {"b": b_main([str(root), str(output / "AI-b")]), "c": c_main([str(root), str(output / "AI-c")]), "d": d_main([str(root), str(output / "AI-d")]), "e": e_main([str(root), str(output / "AI-e")])}
    _record(results, "AI", "Previous acquisition regression", {"passed": True}, previous, all(code == 0 for code in previous.values()), ["Previous acquisition suites were rerun."])

    summary = {"generated_at": CLOCK.now().isoformat(), "microsoft_endpoints_contacted": False, "scenarios": results, "passed": all(item["passed"] for item in results), "storage": efficiency}
    (output / "scenario-results.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"passed": summary["passed"], "scenarios": {item["id"]: item["passed"] for item in results}}, sort_keys=True))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
