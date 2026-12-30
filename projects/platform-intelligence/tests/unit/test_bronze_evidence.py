"""Independent Bronze evidence checks."""

from __future__ import annotations

from platform_intelligence.bronze import BronzeStore
from platform_intelligence.bronze_errors import BronzeIntegrityError, BronzePublicationError
from platform_intelligence.bronze_layer import BronzeEvidenceLayer
from platform_intelligence.bronze_publication import export_samples
import pytest


def test_identical_payloads_are_deduplicated_and_observations_remain_independent(tmp_path):
    store = BronzeStore(tmp_path)
    body = b'{"value":[]}'
    first = store.write_payload("powerbi.capacities", "2026-12-15", "run-a", 1, body, {"extracted_at": "2026-12-15T12:00:00Z", "origin": "simulated_api"}, 0, 200)
    second = store.write_payload("powerbi.capacities", "2026-12-15", "run-b", 1, body, {"extracted_at": "2026-12-16T12:00:00Z", "origin": "simulated_api"}, 0, 200)
    layer = BronzeEvidenceLayer(tmp_path)
    stats = layer.storage_statistics()
    assert first.sha256 == second.sha256
    assert stats["unique_payloads"] == 1
    assert stats["logical_observations"] == 2
    selected = layer.select(cutoff="2026-12-15T12:00:00Z", source_id="powerbi.capacities")
    assert selected["manifest"]["count"] == 1


def test_changed_payloads_remain_independently_retrievable(tmp_path):
    store = BronzeStore(tmp_path)
    store.write_payload("powerbi.capacities", "2026-12-15", "run-a", 1, b'{"value":[1]}', {"extracted_at": "2026-12-15T12:00:00Z", "origin": "simulated_api"}, 1, 200)
    store.write_payload("powerbi.capacities", "2026-12-16", "run-b", 1, b'{"value":[1,2]}', {"extracted_at": "2026-12-16T12:00:00Z", "origin": "simulated_api"}, 2, 200)
    layer = BronzeEvidenceLayer(tmp_path)
    assert layer.storage_statistics()["unique_payloads"] == 2


def test_corrupt_payload_is_not_overwritten(tmp_path):
    layer = BronzeEvidenceLayer(tmp_path)
    recorded = layer.persist_payload(source_id="powerbi.capacities", period="2026-12-15", run_id="run-a", sequence=1, body=b"{}", metadata={"extracted_at": "2026-12-15T12:00:00Z", "origin": "simulated_api"}, status_code=200)
    path = layer.store.payload_path(recorded["payload"]["payload_id"])
    path.write_bytes(b"corrupt")
    with pytest.raises(BronzeIntegrityError):
        layer.store.put_payload(b"{}")
    result = layer.verify()
    assert result["corrupt"]


def test_unknown_origin_cannot_be_published(tmp_path):
    layer = BronzeEvidenceLayer(tmp_path)
    layer.persist_payload(source_id="powerbi.capacities", period="2026-12-15", run_id="run-a", sequence=1, body=b"{}", metadata={"extracted_at": "2026-12-15T12:00:00Z", "origin": "enterprise_http", "evidence_origin": "enterprise_http"}, status_code=200)
    with pytest.raises(BronzePublicationError):
        export_samples(tmp_path, tmp_path / "samples", baseline_id="kinfield-metadata-acquisition-1")
