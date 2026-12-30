"""Generate fictional Bronze samples from an actual acquisition run."""

from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from platform_intelligence.auth import SimulatedAuthProvider
from platform_intelligence.bronze_publication import export_samples, verify_samples
from platform_intelligence.clock import FixedClock, RecordingSleeper
from platform_intelligence.execution import build_client
from platform_intelligence.ingest import IngestionEngine
from platform_intelligence.tenant_state import generate_tenant_state


def main(argv=None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    root = Path(args[0]).resolve()
    runtime = Path(args[1]).resolve()
    destination = Path(args[2]).resolve()
    clock = FixedClock(datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc))
    state = generate_tenant_state(size="small")
    if runtime.exists():
        shutil.rmtree(runtime)
    runtime.mkdir(parents=True, exist_ok=True)
    state.save(runtime / "tenant-state.json")
    client = build_client(root, tenant_state=state, auth=SimulatedAuthProvider(clock), executable=True)
    engine = IngestionEngine(
        root,
        runtime,
        client,
        profile="core",
        clock=clock,
        sleeper=RecordingSleeper(),
        batch_size=100,
        evaluation_time=clock.now(),
        report_definitions={"enabled": True, "acquisition_mode": "initial", "reconciliation_interval_days": 30, "requested_format": None, "workspace_allowlist": [], "report_allowlist": []},
        semantic_model_definitions={"enabled": True, "acquisition_mode": "initial", "reconciliation_interval_days": 30, "requested_format": None, "workspace_allowlist": [], "semantic_model_allowlist": []},
    )
    result = engine.execute(mode="full")
    tmsl_engine = IngestionEngine(
        root,
        runtime,
        client,
        profile="core",
        clock=clock,
        sleeper=RecordingSleeper(),
        batch_size=100,
        evaluation_time=clock.now(),
        run_id=result.run_id + "-tmsl",
        semantic_model_definitions={"enabled": True, "acquisition_mode": "reconciliation", "reconciliation_interval_days": 30, "requested_format": "TMSL", "workspace_allowlist": [], "semantic_model_allowlist": []},
    )
    tmsl_engine.execute(mode="reconciliation", source_ids=["powerbi.modified_workspaces", "powerbi.admin_datasets", "powerbi.workspace_scanner", "fabric.semantic_model_definition"])
    manifest = export_samples(runtime, destination, baseline_id="kinfield-metadata-acquisition-1")
    verification = verify_samples(destination)
    summary = {
        "run_id": result.run_id,
        "status": result.status,
        "tenant_state": state.version,
        "published_sources": manifest.get("published_sources"),
        "verification": verification,
    }
    (destination / "generation-summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, sort_keys=True))
    return 0 if verification["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
