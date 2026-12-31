"""Silver v2 transformation runner."""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

from platform_intelligence.silver_v2 import PARSER_VERSION, TIMING_VERSION
from platform_intelligence.silver_v2.context import TransformContext
from platform_intelligence.silver_v2.contracts import implemented_tables, load_contracts
from platform_intelligence.silver_v2.evidence import DE06B_SOURCES, DEFINITION_SOURCES, EvidenceError, select_evidence
from platform_intelligence.silver_v2.structural import RESTRICTED_TABLES
from platform_intelligence.silver_v2.identity import observation_key
from platform_intelligence.silver_v2.quality import validate_tables
from platform_intelligence.silver_v2.state import compatible, load_state, state_path
from platform_intelligence.silver_v2.storage import promote, write_json, write_observation_timing, write_tables
from platform_intelligence.silver_v2.transform import Builder


IMPLEMENTED = None


def implemented_silver_tables(contracts: dict) -> list[str]:
    tables = implemented_tables(contracts, ("DE-06B", "DE-06C", "DE-06D", "DE-06E", "DE-06F"))
    if "data_quality_issue" not in tables:
        tables.append("data_quality_issue")
    return tables


def de06b_tables(contracts: dict) -> list[str]:
    return implemented_silver_tables(contracts)


def plan(context: TransformContext) -> dict:
    context.validate()
    selected = select_evidence(context.bronze_runtime, context.cutoff)
    sources = sorted({item["observation"].get("source_id") for item in selected["observations"]})
    return {
        "baseline_id": context.baseline_id,
        "cutoff": context.cutoff,
        "observations": len(selected["observations"]),
        "sources": sources,
        "de06b_sources_present": sorted(set(sources) & DE06B_SOURCES),
        "definition_sources_present": sorted(set(sources) & DEFINITION_SOURCES),
        "integrity_ok": selected["integrity"].get("ok"),
        "publication_eligible": context.publication_eligible,
    }


class TransformFault(RuntimeError):
    pass


def _fault(context: TransformContext, point: str) -> None:
    if context.fault == point:
        raise TransformFault(f"Injected transformation fault at {point}")


def transform(context: TransformContext) -> dict:
    started = time.perf_counter()
    context.validate()
    contracts = load_contracts(context.project_root)
    tables_needed = implemented_silver_tables(contracts)
    available = context.cutoff or "current"
    context.run_id = context.run_id or ("sv2-" + observation_key(context.baseline_id, context.schema_version, context.transform_version, available, context.mode)[:16])
    context.started_at = context.cutoff or "2026-12-15T12:00:00Z"
    output_root = context.output_root / context.baseline_id / context.schema_version
    current = output_root / "current"
    staging = output_root / "staging"
    state_file = state_path(context.output_root, context.baseline_id, context.schema_version)
    previous = load_state(state_file)
    if context.mode == "incremental" and not compatible(
        previous,
        schema_version=context.schema_version,
        transform_version=context.transform_version,
        identity_version=context.identity_version,
        authority_version=context.authority_version,
        timing_version=TIMING_VERSION,
        parser_version=PARSER_VERSION,
    ):
        context.mode = "full"
    selected = select_evidence(context.bronze_runtime, context.cutoff)
    selected_ids = [item["observation"]["observation_id"] for item in selected["observations"]]
    if (
        context.mode == "incremental"
        and previous
        and previous.get("processed_observation_ids") == selected_ids
        and (current / "manifest.json").is_file()
    ):
        manifest = json.loads((current / "manifest.json").read_text(encoding="utf-8"))
        manifest["mode"] = "incremental"
        manifest["incremental_reuse"] = True
        return manifest
    builder = Builder(context, selected["observations"])
    tables = builder.build()
    failures = validate_tables(contracts, tables, tables_needed)
    fatal = [row for row in tables["data_quality_issue"] if row.get("severity") == "fatal"]
    if failures or fatal:
        write_json(output_root / "failed-validation.json", {"failures": failures, "fatal": fatal})
        raise RuntimeError("Silver v2 validation failed; processing state was not advanced.")
    _fault(context, "before_persist")
    if staging.exists():
        import shutil

        shutil.rmtree(staging)
    ordinary = [name for name in tables_needed if name not in RESTRICTED_TABLES]
    restricted = [name for name in tables_needed if name in RESTRICTED_TABLES]
    table_manifest = write_tables(contracts, tables, staging / "tables", ordinary)
    restricted_manifest = write_tables(contracts, tables, staging / "restricted", restricted)
    table_manifest.update({name: {**item, "restricted": True, "path": f"restricted/{item['path']}"} for name, item in restricted_manifest.items()})
    timing_manifest = write_observation_timing(staging / "timing" / "observation_timing.parquet", selected["observations"])
    _fault(context, "during_staging")
    elapsed = time.perf_counter() - started
    manifest = {
        "baseline_id": context.baseline_id,
        "schema_version": context.schema_version,
        "transform_version": context.transform_version,
        "identity_version": context.identity_version,
        "authority_version": context.authority_version,
        "run_id": context.run_id,
        "cutoff": context.cutoff,
        "mode": context.mode,
        "run_status": "complete",
        "origins": sorted(builder.origins),
        "observations_selected": len(selected["observations"]),
        "payloads_read": selected["payloads_read"],
        "unique_payloads": selected["unique_payloads"],
        "parsed_reuse": selected["parsed_reuse"],
        "tables": table_manifest,
        "timing": timing_manifest,
        "elapsed_seconds": round(elapsed, 3),
        "publication_eligible": context.publication_eligible,
        "microsoft_endpoints_contacted": False,
    }
    write_json(staging / "manifest.json", manifest)
    _fault(context, "before_promote")
    if context.fault == "invalid_manifest":
        write_json(staging / "manifest.json", {"run_status": "incomplete"})
        raise TransformFault("Injected invalid output manifest")
    promote(staging, current)
    _fault(context, "before_state")
    write_json(
        state_file,
        {
            "run_status": "complete",
            "run_id": context.run_id,
            "schema_version": context.schema_version,
            "transform_version": context.transform_version,
            "identity_version": context.identity_version,
            "authority_version": context.authority_version,
            "timing_version": TIMING_VERSION,
            "parser_version": PARSER_VERSION,
            "processed_observation_ids": [item["observation"]["observation_id"] for item in selected["observations"]],
            "output_manifest": str((current / "manifest.json").as_posix()),
            "completed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
    )
    write_json(current / "manifest.json", manifest)
    return manifest
