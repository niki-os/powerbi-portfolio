"""Gold v2 transformation runner with fail-closed promotion."""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from platform_intelligence.gold_v2 import (
    ANALYTICAL_CONTRACT_VERSION,
    ATTRIBUTION_RULE_VERSION,
    BUSINESS_RULE_VERSION,
    SCHEMA_VERSION,
    SILVER_SCHEMA_VERSION,
    SILVER_TRANSFORM_VERSION,
    TRANSFORM_VERSION,
)
from platform_intelligence.gold_v2.identity import gold_key
from platform_intelligence.gold_v2.io import promote, sha256_file, write_json, write_rows
from platform_intelligence.gold_v2.quality import validate_tables
from platform_intelligence.gold_v2.schema import IMPLEMENTED_TABLES, IMPLEMENTED_VIEWS, TABLE_COLUMNS
from platform_intelligence.gold_v2.silver import load_silver
from platform_intelligence.gold_v2.transform import build_tables


class TransformFault(RuntimeError):
    pass


def state_path(output_root: Path, baseline: str) -> Path:
    return output_root / baseline / SCHEMA_VERSION / "state.json"


def gold_current(output_root: Path, baseline: str) -> Path:
    return output_root / baseline / SCHEMA_VERSION / "current"


def silver_fingerprint(silver_root: Path, baseline: str) -> str:
    tables_dir = silver_root / baseline / SILVER_SCHEMA_VERSION / "current" / "tables"
    digest = []
    if tables_dir.is_dir():
        for path in sorted(tables_dir.glob("*.parquet")):
            digest.append(f"{path.name}:{sha256_file(path)}")
    manifest = silver_root / baseline / SILVER_SCHEMA_VERSION / "current" / "manifest.json"
    if manifest.is_file():
        digest.append(f"manifest:{sha256_file(manifest)}")
    return hashlib.sha256("\n".join(digest).encode("utf-8")).hexdigest()


def config_fingerprint(config: dict) -> str:
    return hashlib.sha256(json.dumps(config, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def transform(
    project_root: Path,
    silver_root: Path,
    output_root: Path,
    baseline: str,
    mode: str = "full",
    fault: str | None = None,
    config_path: Path | None = None,
) -> dict:
    started = time.perf_counter()
    started_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    config = json.loads((config_path or (project_root / "config" / "analytics.json")).read_text(encoding="utf-8"))
    silver = load_silver(silver_root, baseline)
    silver_manifest = silver.get("manifest") or {}
    silver_version = silver_manifest.get("transform_version") or SILVER_TRANSFORM_VERSION
    fingerprint = silver_fingerprint(silver_root, baseline)
    rules_fingerprint = config_fingerprint(config)
    run_id = "gv2-" + gold_key(baseline, SCHEMA_VERSION, TRANSFORM_VERSION, silver_version, fingerprint, rules_fingerprint)[:16]
    output_base = output_root / baseline / SCHEMA_VERSION
    current = output_base / "current"
    staging = output_base / "staging"
    state_file = state_path(output_root, baseline)
    if mode == "incremental" and not fault and current.is_dir() and (current / "manifest.json").is_file() and state_file.is_file():
        previous_state = json.loads(state_file.read_text(encoding="utf-8"))
        if (
            previous_state.get("silver_fingerprint") == fingerprint
            and previous_state.get("transform_version") == TRANSFORM_VERSION
            and previous_state.get("business_rule_version") == BUSINESS_RULE_VERSION
            and previous_state.get("analytical_contract_version") == ANALYTICAL_CONTRACT_VERSION
            and previous_state.get("schema_version") == SCHEMA_VERSION
            and previous_state.get("attribution_rule_version") == ATTRIBUTION_RULE_VERSION
            and previous_state.get("config_fingerprint") == rules_fingerprint
        ):
            manifest = json.loads((current / "manifest.json").read_text(encoding="utf-8"))
            manifest["mode"] = "incremental"
            manifest["incremental_disposition"] = "unchanged_input_reused_current"
            manifest["recomputed_assessment_partitions"] = []
            return manifest
    if staging.exists():
        import shutil

        shutil.rmtree(staging)
    staging.mkdir(parents=True, exist_ok=True)
    tables = build_tables(silver, config, baseline, run_id)
    tables["gold_transformation_run"] = [
        {
            "gold_run_id": run_id,
            "schema_version": SCHEMA_VERSION,
            "transform_version": TRANSFORM_VERSION,
            "analytical_contract_version": ANALYTICAL_CONTRACT_VERSION,
            "business_rule_version": BUSINESS_RULE_VERSION,
            "silver_schema_version": SILVER_SCHEMA_VERSION,
            "silver_transform_version": silver_version,
            "attribution_rule_version": ATTRIBUTION_RULE_VERSION,
            "baseline_id": baseline,
            "mode": mode,
            "started_at": started_at,
            "completed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "run_status": "succeeded",
            "assessment_count": len(config.get("assessment_runs") or []),
        }
    ]
    if fault == "after_build":
        raise TransformFault("Injected transformation fault after build")
    assessment_count = len(config.get("assessment_runs") or [])
    historical = baseline == "kinfield-evidence-4"
    quality = validate_tables(
        tables,
        expected_assessments=assessment_count,
        expected_kpis=assessment_count * 7,
        require_august_pair=historical,
    )
    if not quality["ok"]:
        write_json(staging / "quality-failures.json", quality)
        raise TransformFault("Gold v2 quality validation failed: " + "; ".join(quality["failures"][:8]))
    manifests = {}
    table_dir = staging / "tables"
    for name in IMPLEMENTED_TABLES + IMPLEMENTED_VIEWS:
        manifests[name] = write_rows(table_dir / f"{name}.parquet", tables[name], TABLE_COLUMNS[name])
    if fault == "before_promote":
        write_json(staging / "manifest.json", {"run_status": "failed_before_promote", "gold_run_id": run_id})
        raise TransformFault("Injected transformation fault before promotion")
    completed_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest = {
        "baseline_id": baseline,
        "schema_version": SCHEMA_VERSION,
        "transform_version": TRANSFORM_VERSION,
        "analytical_contract_version": ANALYTICAL_CONTRACT_VERSION,
        "business_rule_version": BUSINESS_RULE_VERSION,
        "silver_schema_version": SILVER_SCHEMA_VERSION,
        "silver_transform_version": silver_version,
        "attribution_rule_version": ATTRIBUTION_RULE_VERSION,
        "gold_run_id": run_id,
        "mode": mode,
        "started_at": started_at,
        "completed_at": completed_at,
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "run_status": "succeeded",
        "origins": silver_manifest.get("origins") or ["historical_replay", "supplementary"],
        "tables": manifests,
        "quality": quality,
        "input": "silver_v2",
        "legacy_gold_overwritten": False,
        "silver_fingerprint": fingerprint,
        "config_fingerprint": rules_fingerprint,
        "incremental_disposition": "rebuilt_assessment_partitions" if mode == "incremental" else "full_rebuild",
        "recomputed_assessment_partitions": [
            f"{run['assessment_date']}|{run['assessment_version']}" for run in config.get("assessment_runs") or []
        ],
        "incremental_granularity": "assessment_partition_rebuild",
    }
    write_json(staging / "manifest.json", manifest)
    promote(staging, current)
    write_json(
        state_path(output_root, baseline),
        {
            "baseline_id": baseline,
            "schema_version": SCHEMA_VERSION,
            "transform_version": TRANSFORM_VERSION,
            "silver_transform_version": silver_version,
            "attribution_rule_version": ATTRIBUTION_RULE_VERSION,
            "business_rule_version": BUSINESS_RULE_VERSION,
            "analytical_contract_version": ANALYTICAL_CONTRACT_VERSION,
            "schema_version": SCHEMA_VERSION,
            "gold_run_id": run_id,
            "last_success_at": completed_at,
            "mode": mode,
            "silver_fingerprint": fingerprint,
            "config_fingerprint": rules_fingerprint,
        },
    )
    return manifest
