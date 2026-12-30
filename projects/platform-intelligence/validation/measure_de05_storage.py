"""Measure local Bronze storage efficiency from actual persisted evidence."""

from __future__ import annotations

import json
import shutil
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from platform_intelligence.auth import SimulatedAuthProvider
from platform_intelligence.bronze_layer import BronzeEvidenceLayer
from platform_intelligence.clock import FixedClock, RecordingSleeper
from platform_intelligence.execution import build_client
from platform_intelligence.ingest import IngestionEngine
from platform_intelligence.tenant_state import generate_tenant_state, revise_report_definition


CLOCK = FixedClock(datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc))
REPORT = {"enabled": True, "acquisition_mode": "initial", "reconciliation_interval_days": 30, "requested_format": None, "workspace_allowlist": [], "report_allowlist": []}
MODEL = {"enabled": True, "acquisition_mode": "initial", "reconciliation_interval_days": 30, "requested_format": None, "workspace_allowlist": [], "semantic_model_allowlist": []}
SOURCES = [
    "powerbi.modified_workspaces",
    "powerbi.workspace_scanner",
    "fabric.report_definition",
    "fabric.semantic_model_definition",
    "supplementary.ownership_registry",
]


def _engine(root: Path, runtime: Path, state, clock):
    client = build_client(root, tenant_state=state, auth=SimulatedAuthProvider(clock), executable=True)
    return IngestionEngine(
        root,
        runtime,
        client,
        profile="core",
        clock=clock,
        sleeper=RecordingSleeper(),
        batch_size=100,
        evaluation_time=clock.now(),
        report_definitions=REPORT,
        semantic_model_definitions=MODEL,
    )


def main(argv=None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    root = Path(args[0]).resolve()
    runtime = Path(args[1]).resolve()
    output = Path(args[2]).resolve()
    if runtime.exists():
        shutil.rmtree(runtime)
    runtime.mkdir(parents=True, exist_ok=True)
    state = generate_tenant_state(size="small")
    engine = _engine(root, runtime, state, CLOCK)
    engine.execute(mode="full", source_ids=SOURCES)
    later = CLOCK.now() + timedelta(hours=2)
    state.simulation_time = later.strftime("%Y-%m-%dT%H:%M:%SZ")
    engine.clock = FixedClock(later)
    engine.evaluation_time = later
    engine.observation = later.strftime("%Y-%m-%dT%H:%M:%SZ")
    engine.execute(mode="reconciliation", source_ids=SOURCES)
    revise_report_definition(state, "Sales Performance", workspace_id=state.workspaces[0]["id"], changed=True, touch_workspace=True)
    changed = later + timedelta(hours=2)
    state.simulation_time = changed.strftime("%Y-%m-%dT%H:%M:%SZ")
    engine.clock = FixedClock(changed)
    engine.evaluation_time = changed
    engine.observation = changed.strftime("%Y-%m-%dT%H:%M:%SZ")
    changed_engine = IngestionEngine(
        root,
        runtime,
        engine.client,
        profile="core",
        clock=FixedClock(changed),
        sleeper=RecordingSleeper(),
        batch_size=100,
        evaluation_time=changed,
        run_id="changed-definition",
        report_definitions={**REPORT, "acquisition_mode": "reconciliation"},
        semantic_model_definitions=MODEL,
    )
    changed_engine.execute(mode="reconciliation", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner", "fabric.report_definition"])
    tmsl = IngestionEngine(
        root,
        runtime,
        engine.client,
        profile="core",
        clock=FixedClock(changed),
        sleeper=RecordingSleeper(),
        batch_size=100,
        evaluation_time=changed,
        run_id="tmsl-envelope",
        semantic_model_definitions={**MODEL, "acquisition_mode": "reconciliation", "requested_format": "TMSL"},
    )
    tmsl.execute(mode="reconciliation", source_ids=["powerbi.modified_workspaces", "powerbi.admin_datasets", "powerbi.workspace_scanner", "fabric.semantic_model_definition"])
    layer = BronzeEvidenceLayer(runtime)
    started = time.perf_counter()
    integrity = layer.verify()
    integrity_seconds = round(time.perf_counter() - started, 4)
    started = time.perf_counter()
    selection = layer.select(cutoff="2026-12-15T16:00:00Z")
    selection_seconds = round(time.perf_counter() - started, 4)
    stats = layer.storage_statistics()
    legacy_bytes = 0
    if (runtime / "bronze").is_dir():
        legacy_bytes = sum(path.stat().st_size for path in (runtime / "bronze").rglob("*") if path.is_file())
    comparable_reduction = None
    if legacy_bytes:
        comparable_reduction = round(100.0 * (1 - (stats["physical_storage_bytes"] / legacy_bytes)), 2)
    result = {
        "scenario": "repeated identical acquisition, changed definition, TMDL/TMSL envelopes, repeated supplementary snapshot",
        "integrity_ok": integrity["ok"],
        "integrity_seconds": integrity_seconds,
        "selection_count": selection["manifest"]["count"],
        "selection_seconds": selection_seconds,
        "legacy_bronze_bytes": legacy_bytes,
        "v2_physical_storage_bytes": stats["physical_storage_bytes"],
        "comparable_overall_storage_reduction_percent": comparable_reduction,
        "limitations": [
            "Legacy Bronze keeps per-run copies. The versioned store is additional, not a replacement, so overall reduction is not claimed from this dual-write layout.",
            "Measurements are local filesystem bytes for this fictional scenario. They are not enterprise savings.",
        ],
        **stats,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, sort_keys=True))
    return 0 if integrity["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
