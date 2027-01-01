"""Local commands for the demonstration ingestion framework."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from platform_intelligence import __version__
from platform_intelligence.clock import Clock, Sleeper
from platform_intelligence.config import ConfigError, load_project
from platform_intelligence.runner import default_window, execute_many, execute_source, parse_window


def _project_root(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).resolve()
    cwd = Path.cwd()
    if (cwd / "config" / "sources.json").is_file():
        return cwd
    raise ConfigError("Run this command from projects/platform-intelligence or pass --project.")


def _add_ingest_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--mode", default="full", choices=["full", "incremental", "backfill", "reconciliation", "targeted"])
    parser.add_argument("--profile", default="core", choices=["core", "extended"])
    parser.add_argument("--source", action="append", default=[], help="Optional source identifier. Repeatable.")
    parser.add_argument("--window", help="Inclusive observation window, for example 2026-12-14:2026-12-15.")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--batch-size", type=int, help="Scanner batch size for this run. Documented API limit remains 100.")
    parser.add_argument("--size", default="small", choices=["small", "demo"])
    parser.add_argument("--evaluation-time", default="2026-12-15T12:00:00Z")
    parser.add_argument("--enable-report-definitions", action="store_true", help="Enable optional report definition acquisition for this run.")
    parser.add_argument("--enable-semantic-model-definitions", action="store_true", help="Enable optional semantic model definition acquisition for this run.")


def _print_manifests(manifests: list[dict]) -> int:
    for manifest in manifests:
        print(manifest.get("summary", manifest["source_id"]))
    failed = [item for item in manifests if item.get("completeness_status") != "complete"]
    if failed:
        print(f"{len(failed)} source(s) incomplete.", file=sys.stderr)
        return 1
    return 0


def _hoist_globals(argv: list[str]) -> list[str]:
    """Allow --project and --runtime before or after the subcommand."""
    hoisted: list[str] = []
    rest: list[str] = []
    index = 0
    valued = {"--project", "--runtime"}
    while index < len(argv):
        token = argv[index]
        name = token.split("=", 1)[0]
        if name in valued:
            hoisted.append(token)
            if "=" not in token:
                index += 1
                if index < len(argv):
                    hoisted.append(argv[index])
            index += 1
            continue
        rest.append(token)
        index += 1
    return hoisted + rest


def _inspect_scoring(args, output: Path) -> int:
    import pyarrow.parquet as pq

    gold = output / "gold"
    mapping = {
        "inspect-assessment": "FactAssessmentPlatform",
        "inspect-subjects": "FactAssessmentSubject",
        "inspect-kpi-scores": "FactAssessmentKPIScore",
        "inspect-critical": "FactCriticalCondition",
        "inspect-opportunities": "FactImprovementOpportunity",
    }
    path = gold / f"{mapping[args.command]}.parquet"
    if not path.is_file():
        print("Scoring tables are missing. Run run-assessments first.", file=sys.stderr)
        return 2
    rows = pq.read_table(path).to_pylist()
    if args.command == "inspect-opportunities" and getattr(args, "assessment_date", None):
        rows = [row for row in rows if row.get("assessment_date") == args.assessment_date]
    for row in rows:
        print(json.dumps(row, sort_keys=True, default=str))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="platform-intelligence", description="Run the demonstration platform ingestion framework.")
    parser.add_argument("--project", help="Project directory. Defaults to the current directory when config/sources.json is present.")
    parser.add_argument("--runtime", help="Runtime directory. Defaults to <project>/runtime.")
    parser.add_argument("--version", action="store_true", help="Print the package version and exit.")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("sources", help="List configured sources.")
    sub.add_parser("validate-config", help="Validate the source registry and runtime settings.")

    run = sub.add_parser("run", help="Extract one source, a group, or the smoke group.")
    run.add_argument("--source", help="Source identifier.")
    run.add_argument("--group", help="Named source group. Use 'smoke' for the smoke demonstration.")
    run.add_argument("--all-smoke", action="store_true", help="Run the smoke group.")
    run.add_argument("--window", help="Inclusive observation window, for example 2026-04-02:2026-04-03.")
    run.add_argument("--scenario", default="success", help="Deterministic simulator scenario.")
    run.add_argument("--transport", default="fixture", choices=["fixture", "tenant-state"], help="Fixture replay or tenant-state simulator.")
    sub.add_parser("validate-catalog", help="Validate the source contract catalog.")
    generate_state = sub.add_parser("generate-tenant-state", help="Generate deterministic fictional tenant state.")
    generate_state.add_argument("--output", help="Output JSON path.")
    generate_state.add_argument("--seed", type=int, default=20261229)
    generate_state.add_argument("--size", default="small", choices=["small", "demo"])
    simulate = sub.add_parser("simulate-endpoint", help="Call one catalog source through the demonstration client.")
    simulate.add_argument("--source", required=True)
    simulate.add_argument("--query", action="append", default=[], help="Query pair key=value.")
    simulate.add_argument("--enable-preview", action="append", default=[])
    demo = sub.add_parser("run-demo-scenarios", help="Execute DE-03 demonstration scenarios A-K.")
    demo.add_argument("--output", help="Directory for sanitized scenario evidence.")
    sub.add_parser("generate", help="Generate the deterministic Kinfield evidence fixtures.")
    sub.add_parser("validate-evidence", help="Check generated Kinfield evidence without calculating KPIs.")
    replay = sub.add_parser("replay", help="Ingest Kinfield history through the simulator.")
    replay.add_argument("--profile", default="kinfield", choices=["kinfield"], help="Evidence profile.")
    recover = sub.add_parser("recover-activity", help="Ingest the recovered August 15 activity day.")
    recover.add_argument("--profile", default="kinfield", choices=["kinfield"], help="Evidence profile.")
    analytics = sub.add_parser("build-analytics", help="Build Silver and Gold KPI actuals from a Bronze runtime.")
    analytics.add_argument("--bronze", required=True, help="Bronze runtime directory containing bronze/, logs/, and checkpoints/.")
    analytics.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    silver = sub.add_parser("build-silver", help="Normalize trusted Bronze extracts into Silver tables.")
    silver.add_argument("--bronze", required=True, help="Bronze runtime directory.")
    silver.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    validate_silver = sub.add_parser("validate-silver", help="Check Silver tables and the recorded coverage gaps.")
    validate_silver.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    gold = sub.add_parser("build-gold", help="Build Gold tables and KPI actuals from existing Silver tables.")
    gold.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    kpis = sub.add_parser("calculate-kpis", help="Calculate the 22 KPI actuals from existing Silver tables.")
    kpis.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    coverage = sub.add_parser("inspect-coverage", help="Print KPI evidence status for each assessment date.")
    coverage.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    export = sub.add_parser("export-analytics", help="Copy Power BI-ready Gold CSV tables to an export directory.")
    export.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    export.add_argument("--export", required=True, help="Directory that receives the Gold CSV files.")
    validate_analytics = sub.add_parser("validate-analytics", help="Independently check Gold KPI actuals. Does not calculate scores.")
    validate_analytics.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    validate_score_config = sub.add_parser("validate-scoring-config", help="Validate a versioned scoring configuration.")
    validate_score_config.add_argument("--config", help="Scoring configuration path. Defaults to config/scoring/kinfield-score-1.json.")
    run_scores = sub.add_parser("run-assessments", help="Score historical assessments from Gold KPI actuals.")
    run_scores.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    run_scores.add_argument("--config", help="Scoring configuration path.")
    run_scores.add_argument("--assessment-date", help="Optional assessment date.")
    run_scores.add_argument("--assessment-version", help="Optional assessment version.")
    run_one = sub.add_parser("run-assessment", help="Score one assessment version.")
    run_one.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    run_one.add_argument("--config", help="Scoring configuration path.")
    run_one.add_argument("--assessment-date", required=True, help="Assessment date.")
    run_one.add_argument("--assessment-version", default="kinfield-assessment-1", help="Assessment version.")
    inspect_assessment = sub.add_parser("inspect-assessment", help="Print platform assessment results.")
    inspect_assessment.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    inspect_subjects = sub.add_parser("inspect-subjects", help="Print subject scores.")
    inspect_subjects.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    inspect_kpis = sub.add_parser("inspect-kpi-scores", help="Print KPI scores.")
    inspect_kpis.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    inspect_critical = sub.add_parser("inspect-critical", help="Print critical-condition results.")
    inspect_critical.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    inspect_opportunities = sub.add_parser("inspect-opportunities", help="Print improvement opportunities.")
    inspect_opportunities.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    inspect_opportunities.add_argument("--assessment-date", help="Optional assessment date.")
    validate_scoring = sub.add_parser("validate-scoring", help="Independently check scoring outputs.")
    validate_scoring.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    reproduce = sub.add_parser("reproduce-assessment", help="Score assessments under a specified configuration without replacing official kinfield-score-1 results.")
    reproduce.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    reproduce.add_argument("--config", required=True, help="Alternative scoring configuration path.")
    export_scoring = sub.add_parser("export-scoring", help="Copy Power BI-ready scoring tables to an export directory.")
    export_scoring.add_argument("--output", help="Analytical output directory. Defaults to <runtime>/analytics.")
    export_scoring.add_argument("--export", required=True, help="Directory that receives the scoring CSV files.")
    sub.add_parser("inspect-sources", help="List executable catalog sources and profile eligibility.")
    inspect_deps = sub.add_parser("inspect-dependencies", help="Print catalog source dependencies.")
    inspect_deps.add_argument("--source", help="Optional source identifier.")
    plan_ingest = sub.add_parser("plan-ingest", help="Produce a catalog-driven ingestion plan without committing evidence.")
    _add_ingest_args(plan_ingest)
    ingest = sub.add_parser("ingest", help="Execute catalog-driven tenant-state ingestion.")
    _add_ingest_args(ingest)
    ingest.add_argument("--resource", action="append", default=[], help="Optional discovered resource identifier.")
    sub.add_parser("resume-ingest", help="Resume an interrupted catalog-driven ingestion run.")
    sub.add_parser("retry-failed", help="Retry failed catalog-driven ingestion tasks.")
    sub.add_parser("inspect-run", help="Print the latest ingestion run summary.")
    inspect_task = sub.add_parser("inspect-task", help="Print one ingestion task record.")
    inspect_task.add_argument("--logical-id", required=True)
    sub.add_parser("inspect-checkpoints", help="Print catalog-driven checkpoints.")
    sub.add_parser("inspect-completeness", help="Print acquisition completeness for the latest run.")
    sub.add_parser("inspect-scanner-coverage", help="Print Scanner metadata coverage for the latest run.")
    sub.add_parser("inspect-report-definitions", help="Print report definition coverage for the latest run.")
    sub.add_parser("inspect-semantic-model-definitions", help="Print semantic model definition coverage for the latest run.")
    sub.add_parser("inspect-metadata-acquisition", help="Print a consolidated Scanner and definition acquisition summary.")
    de041b = sub.add_parser("run-de041b-scenarios", help="Execute DE-04.1B Scanner metadata scenarios A-T.")
    de041b.add_argument("--output", help="Directory for sanitized scenario evidence.")
    demo_ingest = sub.add_parser("demo-ingest", help="Generate fictional tenant state and run Core discovery and acquisition.")
    demo_ingest.add_argument("--profile", default="core", choices=["core", "extended"])
    demo_ingest.add_argument("--size", default="small", choices=["small", "demo"])
    de041c = sub.add_parser("run-de041c-scenarios", help="Execute DE-04.1C report definition scenarios A-X.")
    de041c.add_argument("--output", help="Directory for sanitized scenario evidence.")
    de041d = sub.add_parser("run-de041d-scenarios", help="Execute DE-04.1D semantic model definition scenarios A-AE.")
    de041d.add_argument("--output", help="Directory for sanitized scenario evidence.")
    de041e = sub.add_parser("run-de041e-scenarios", help="Execute DE-04.1E integrated metadata scenarios A-AE.")
    de041e.add_argument("--output", help="Directory for sanitized scenario evidence.")
    de04 = sub.add_parser("run-de04-scenarios", help="Execute DE-04 validation scenarios A-S.")
    de04.add_argument("--output", help="Directory for sanitized scenario evidence.")
    de05 = sub.add_parser("run-de05-scenarios", help="Execute DE-05 Bronze evidence scenarios A-AI.")
    de05.add_argument("--output", help="Directory for sanitized scenario evidence.")
    sub.add_parser("inspect-bronze", help="Print a sanitized Bronze evidence summary.")
    list_obs = sub.add_parser("list-bronze-observations", help="List sanitized Bronze observations.")
    list_obs.add_argument("--source", help="Optional source identifier.")
    inspect_obs = sub.add_parser("inspect-bronze-observation", help="Print one sanitized Bronze observation.")
    inspect_obs.add_argument("--observation", required=True)
    inspect_run = sub.add_parser("inspect-bronze-run", help="Select evidence for one acquisition run.")
    inspect_run.add_argument("--run", required=True)
    inspect_resource = sub.add_parser("inspect-bronze-resource", help="List evidence history for one resource.")
    inspect_resource.add_argument("--resource", required=True)
    sub.add_parser("verify-bronze-integrity", help="Verify payload integrity and report missing or corrupt payloads.")
    sub.add_parser("inspect-bronze-storage", help="Print local Bronze storage statistics.")
    select_evidence = sub.add_parser("select-bronze-evidence", help="Select evidence available at an explicit cutoff.")
    select_evidence.add_argument("--cutoff", required=True)
    select_evidence.add_argument("--source")
    select_evidence.add_argument("--resource")
    replay_evidence = sub.add_parser("replay-bronze-evidence", help="Replay a logical evidence selection without contacting Microsoft.")
    replay_evidence.add_argument("--cutoff")
    replay_evidence.add_argument("--source")
    replay_evidence.add_argument("--run")
    export_samples = sub.add_parser("export-bronze-samples", help="Export approved fictional Bronze samples.")
    export_samples.add_argument("--destination", required=True)
    export_samples.add_argument("--baseline", required=True)
    verify_samples = sub.add_parser("verify-bronze-samples", help="Verify exported fictional Bronze samples.")
    verify_samples.add_argument("--destination", required=True)
    import_legacy = sub.add_parser("import-legacy-bronze", help="Import legacy Bronze evidence without modifying originals.")
    restricted = sub.add_parser("inspect-bronze-payload", help="Print a restricted original payload. Requires --restricted.")
    restricted.add_argument("--observation", required=True)
    restricted.add_argument("--restricted", action="store_true")
    sub.add_parser("validate-silver-contracts", help="Validate approved Silver machine-readable contracts.")
    plan_silver = sub.add_parser("plan-silver-v2", help="Plan a Silver v2 transformation without writing tables.")
    plan_silver.add_argument("--bronze", help="Bronze runtime directory. Defaults to --runtime.")
    plan_silver.add_argument("--baseline", default="kinfield-metadata-acquisition-1")
    plan_silver.add_argument("--cutoff")
    plan_silver.add_argument("--output", help="Silver v2 output directory. Defaults to <runtime>/silver-v2.")
    transform_silver = sub.add_parser("transform-silver-v2", help="Transform DE-06B through DE-06F Silver v2 domains from Bronze evidence.")
    transform_silver.add_argument("--bronze", help="Bronze runtime directory. Defaults to --runtime.")
    transform_silver.add_argument("--baseline", default="kinfield-metadata-acquisition-1")
    transform_silver.add_argument("--cutoff")
    transform_silver.add_argument("--mode", default="full", choices=["full", "incremental"])
    transform_silver.add_argument("--output", help="Silver v2 output directory. Defaults to <runtime>/silver-v2.")
    inspect_silver = sub.add_parser("inspect-silver-v2", help="Inspect Silver v2 transformation status and tables.")
    inspect_silver.add_argument("--baseline", default="kinfield-metadata-acquisition-1")
    inspect_silver.add_argument("--output", help="Silver v2 output directory. Defaults to <runtime>/silver-v2.")
    inspect_silver.add_argument("--table")
    query_silver = sub.add_parser("query-silver-v2", help="Run DuckDB SQL against Silver v2 Parquet output.")
    query_silver.add_argument("--baseline", default="kinfield-metadata-acquisition-1")
    query_silver.add_argument("--output", help="Silver v2 output directory. Defaults to <runtime>/silver-v2.")
    query_silver.add_argument("--sql", required=True)
    publish_silver = sub.add_parser("publish-silver-samples", help="Publish approved fictional Silver v2 CSV samples.")
    publish_silver.add_argument("--baseline", default="kinfield-metadata-acquisition-1")
    publish_silver.add_argument("--silver", help="Silver v2 output directory. Defaults to <runtime>/silver-v2.")
    publish_silver.add_argument("--destination", default="sample-data/silver")
    transform_gold = sub.add_parser("transform-gold-v2", help="Transform Gold v2 analytical tables from Silver v2 evidence.")
    transform_gold.add_argument("--silver", help="Silver v2 output directory. Defaults to <runtime>/silver-v2.")
    transform_gold.add_argument("--baseline", default="kinfield-evidence-4")
    transform_gold.add_argument("--mode", default="full", choices=["full", "incremental"])
    transform_gold.add_argument("--output", help="Gold v2 output directory. Defaults to <runtime>/gold-v2.")
    transform_gold.add_argument("--fault", help="Optional injected fault point for recovery tests.")
    transform_gold.add_argument("--config", help="Optional analytics configuration path. Defaults to config/analytics.json.")
    inspect_gold = sub.add_parser("inspect-gold-v2", help="Inspect Gold v2 transformation status and tables.")
    inspect_gold.add_argument("--baseline", default="kinfield-evidence-4")
    inspect_gold.add_argument("--output", help="Gold v2 output directory. Defaults to <runtime>/gold-v2.")
    inspect_gold.add_argument("--table")
    query_gold = sub.add_parser("query-gold-v2", help="Run DuckDB SQL against Gold v2 Parquet output.")
    query_gold.add_argument("--baseline", default="kinfield-evidence-4")
    query_gold.add_argument("--output", help="Gold v2 output directory. Defaults to <runtime>/gold-v2.")
    query_gold.add_argument("--sql", required=True)
    publish_gold = sub.add_parser("publish-gold-samples", help="Publish approved fictional Gold v2 CSV samples.")
    publish_gold.add_argument("--baseline", default="kinfield-evidence-4")
    publish_gold.add_argument("--gold", help="Gold v2 output directory. Defaults to <runtime>/gold-v2.")
    publish_gold.add_argument("--destination", default="sample-data/gold")

    args = parser.parse_args(_hoist_globals(list(argv) if argv is not None else sys.argv[1:]))
    if args.version:
        print(__version__)
        return 0
    if not args.command:
        parser.print_help()
        return 2
    try:
        root = _project_root(args.project)
        config = load_project(root)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    if args.command == "validate-config":
        print(f"Configuration {config.config_version} is valid. {len(config.sources)} sources.")
        return 0
    if args.command == "validate-catalog":
        from platform_intelligence.catalog_runtime import CatalogRuntime
        from platform_intelligence.source_contracts import validate_project_catalog

        errors = validate_project_catalog(root)
        if errors:
            for item in errors:
                print(item, file=sys.stderr)
            return 1
        catalog = CatalogRuntime.load(root)
        findings = catalog.compatibility_report(config.sources)
        if findings:
            for item in findings:
                print(item, file=sys.stderr)
            return 1
        from platform_intelligence.catalog_execution import load_executable_catalog

        executable = load_executable_catalog(root)
        print(f"Catalog {catalog.catalog.get('catalog_version')} is valid. {len(catalog.sources)} sources.")
        print(f"Executable catalog {executable.get('catalog_version')} is valid. {len(executable.get('sources', []))} sources.")
        return 0
    if args.command == "generate-tenant-state":
        from platform_intelligence.tenant_state import generate_tenant_state

        state = generate_tenant_state(seed=args.seed, size=args.size)
        output = Path(args.output).resolve() if args.output else root / "runtime" / "tenant-state.json"
        state.save(output)
        print(f"Wrote tenant state {state.version} seed={state.seed} workspaces={len(state.workspaces)} to {output}")
        return 0
    if args.command == "simulate-endpoint":
        from platform_intelligence.execution import build_client
        from platform_intelligence.source_contracts import ContractError

        query = []
        for item in args.query:
            key, value = item.split("=", 1)
            query.append((key, value))
        client = build_client(root, mode="demonstration", preview_enabled=set(args.enable_preview))
        try:
            response = client.execute_source(args.source, query=tuple(query))
        except ContractError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(json.dumps({"status": response.status_code, "origin": response.origin, "bytes": len(response.body)}, sort_keys=True))
        return 0 if response.status_code < 400 else 1
    if args.command == "run-demo-scenarios":
        sys.path.insert(0, str(root))
        from validation.run_de03_scenarios import main as scenario_main

        output = Path(args.output).resolve() if args.output else root / "runtime" / "de03-scenarios"
        return scenario_main([str(root), str(output)])
    if args.command == "sources":
        for source in config.sources.values():
            print(f"{source.id}\t{source.family}\t{source.classification}\t{source.strategy}")
        return 0
    if args.command == "generate":
        sys.path.insert(0, str(root))
        from generation.generate_evidence import generate

        result = generate(root)
        print(f"Generated Kinfield evidence. activity={result['activity_events']} refreshes={result['refresh_attempts']} snapshots={result['snapshot_count']}")
        return 0
    if args.command == "validate-evidence":
        sys.path.insert(0, str(root))
        from validation.validate_evidence import main as validate_main

        return validate_main(["validate-evidence", str(root)])
    runtime = Path(args.runtime).resolve() if args.runtime else root / config.runtime_dir_name
    if args.command in {
        "inspect-sources",
        "inspect-dependencies",
        "plan-ingest",
        "ingest",
        "resume-ingest",
        "retry-failed",
        "inspect-run",
        "inspect-task",
        "inspect-checkpoints",
        "inspect-completeness",
        "inspect-scanner-coverage",
        "inspect-report-definitions",
        "inspect-semantic-model-definitions",
        "inspect-metadata-acquisition",
        "run-de041b-scenarios",
        "run-de041c-scenarios",
        "run-de041d-scenarios",
        "run-de041e-scenarios",
        "demo-ingest",
        "run-de04-scenarios",
        "run-de05-scenarios",
        "inspect-bronze",
        "list-bronze-observations",
        "inspect-bronze-observation",
        "inspect-bronze-run",
        "inspect-bronze-resource",
        "verify-bronze-integrity",
        "inspect-bronze-storage",
        "select-bronze-evidence",
        "replay-bronze-evidence",
        "export-bronze-samples",
        "verify-bronze-samples",
        "import-legacy-bronze",
        "inspect-bronze-payload",
    }:
        return _handle_ingest_command(args, root, runtime)
    output = Path(args.output).resolve() if getattr(args, "output", None) else runtime / "analytics"
    if args.command == "validate-analytics":
        sys.path.insert(0, str(root))
        from validation.validate_analytics import main as validate_analytics_main

        return validate_analytics_main([str(output)])
    if args.command == "validate-scoring-config":
        from platform_intelligence.scoring.config import ScoringConfigError, load_scoring_config

        path = Path(args.config).resolve() if args.config else root / "config" / "scoring" / "kinfield-score-1.json"
        try:
            config = load_scoring_config(path)
        except (ScoringConfigError, OSError, json.JSONDecodeError) as exc:
            print(f"Scoring configuration error: {exc}", file=sys.stderr)
            return 2
        print(f"Scoring configuration {config['configuration_id']} is valid. {len(config['kpis'])} KPIs.")
        return 0
    if args.command in {"run-assessments", "run-assessment", "reproduce-assessment"}:
        from platform_intelligence.scoring.config import ScoringConfigError
        from platform_intelligence.scoring.pipeline import run_assessments

        config_path = Path(args.config).resolve() if getattr(args, "config", None) else None
        official = args.command != "reproduce-assessment"
        if args.command == "reproduce-assessment" and config_path is None:
            print("reproduce-assessment requires --config.", file=sys.stderr)
            return 2
        try:
            summary = run_assessments(
                root,
                output,
                config_path=config_path,
                assessment_date=getattr(args, "assessment_date", None),
                assessment_version=getattr(args, "assessment_version", None) if args.command == "run-assessment" else None,
                official=official,
            )
        except (ScoringConfigError, FileNotFoundError, OSError) as exc:
            print(f"Scoring error: {exc}", file=sys.stderr)
            return 2
        print(
            f"Scoring written. kpi_scores={summary['kpi_score_rows']} subjects={summary['subject_rows']} "
            f"platforms={summary['platform_rows']} critical={summary['critical_rows']} "
            f"opportunities={summary['opportunity_rows']} elapsed_seconds={summary['elapsed_seconds']}"
        )
        return 0
    if args.command in {"inspect-assessment", "inspect-subjects", "inspect-kpi-scores", "inspect-critical", "inspect-opportunities"}:
        return _inspect_scoring(args, output)
    if args.command == "validate-scoring":
        sys.path.insert(0, str(root))
        from validation.validate_scoring import main as validate_scoring_main

        return validate_scoring_main([str(output)])
    if args.command == "export-scoring":
        import shutil

        gold_dir = output / "gold"
        export_dir = Path(args.export).resolve()
        names = [
            "FactAssessmentKPIScore",
            "FactAssessmentSubject",
            "FactAssessmentPlatform",
            "FactCriticalCondition",
            "FactImprovementOpportunity",
            "DimScoringConfiguration",
            "DimScoringCurve",
            "FactScoringCurvePoint",
            "DimSubjectWeight",
            "DimKPIWeight",
            "DimGradeBoundary",
            "DimCriticalCondition",
        ]
        if not (gold_dir / "FactAssessmentPlatform.parquet").is_file():
            print("Scoring tables are missing. Run run-assessments first.", file=sys.stderr)
            return 2
        export_dir.mkdir(parents=True, exist_ok=True)
        copied = 0
        for name in names:
            source = gold_dir / f"{name}.csv"
            if source.is_file():
                shutil.copy2(source, export_dir / source.name)
                copied += 1
        print(f"Exported {copied} scoring CSV tables.")
        return 0 if copied else 1
    if args.command == "build-analytics":
        from platform_intelligence.analytics.pipeline import build_analytics

        summary = build_analytics(root, Path(args.bronze).resolve(), output)
        print(
            f"Analytics tables written. silver_activity={summary['silver']['activity_rows_after']} "
            f"kpi_rows={summary['gold']['kpi_rows']} elapsed_seconds={summary['elapsed_seconds']}"
        )
        return 0
    if args.command == "build-silver":
        from platform_intelligence.silver.build import build_silver

        summary = build_silver(Path(args.bronze).resolve(), output)
        print(f"Silver tables written. activity={summary['activity_rows_after']} missing_days={len(summary['missing_activity_days'])}")
        return 0
    if args.command == "validate-silver":
        summary_path = output / "silver" / "silver-summary.json"
        if not summary_path.is_file():
            print(f"Missing {summary_path.name}", file=sys.stderr)
            return 2
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        if summary.get("checksum_failures"):
            print("Silver input has checksum failures.", file=sys.stderr)
            return 1
        print(
            f"Silver valid. activity={summary['activity_rows_after']} "
            f"missing_days={','.join(summary.get('missing_activity_days') or []) or 'none'}"
        )
        return 0
    if args.command in {"build-gold", "calculate-kpis"}:
        from platform_intelligence.analytics.pipeline import load_analytics_config
        from platform_intelligence.gold.build import build_gold

        silver_dir = output / "silver"
        if not (silver_dir / "silver-summary.json").is_file():
            print("Silver tables are missing. Run build-silver first.", file=sys.stderr)
            return 2
        summary = build_gold(silver_dir, output, load_analytics_config(root))
        print(f"Gold tables written. kpi_rows={summary['kpi_rows']} contribution_rows={summary['contribution_rows']}")
        return 0
    if args.command == "inspect-coverage":
        matrix_path = output / "gold" / "kpi-actual-matrix.json"
        if not matrix_path.is_file():
            print("KPI matrix is missing. Run build-analytics first.", file=sys.stderr)
            return 2
        matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
        for day, kpis in matrix.items():
            blocked = [kpi_id for kpi_id, row in kpis.items() if not row.get("official_eligible")]
            print(f"{day}\tofficial={len(kpis) - len(blocked)}\twithheld={len(blocked)}\t{','.join(blocked)}")
        return 0
    if args.command == "export-analytics":
        import shutil

        gold_dir = output / "gold"
        export_dir = Path(args.export).resolve()
        if not gold_dir.is_dir():
            print("Gold tables are missing. Run build-analytics first.", file=sys.stderr)
            return 2
        export_dir.mkdir(parents=True, exist_ok=True)
        copied = 0
        for path in sorted(gold_dir.glob("*.csv")):
            shutil.copy2(path, export_dir / path.name)
            copied += 1
        print(f"Exported {copied} Gold CSV tables.")
        return 0 if copied else 1
    if args.command == "recover-activity":
        from platform_intelligence.replay import recover_activity

        summary = recover_activity(config, runtime, root / "fixtures" / "kinfield")
        print(
            f"Recovered activity day={summary['recovered_day']} available_at={summary['available_at']} "
            f"status={summary['completeness_status']}"
        )
        return 0 if summary["completeness_status"] == "complete" else 1
    if args.command == "replay":
        from platform_intelligence.replay import replay_kinfield

        summary = replay_kinfield(config, runtime, root / "fixtures" / "kinfield")
        print(
            f"Replay manifests={summary['manifest_count']} incomplete={len(summary['incomplete'])} "
            f"snapshots={len(summary['snapshot_dates'])} extracted_at={summary['extracted_at']}"
        )
        if summary["incomplete"]:
            print(f"{len(summary['incomplete'])} source extraction(s) incomplete.", file=sys.stderr)
            return 1
        return 0
    if args.command in {
        "validate-silver-contracts",
        "plan-silver-v2",
        "transform-silver-v2",
        "inspect-silver-v2",
        "query-silver-v2",
        "publish-silver-samples",
    }:
        return _handle_silver_v2_command(args, root, runtime)
    if args.command in {
        "transform-gold-v2",
        "inspect-gold-v2",
        "query-gold-v2",
        "publish-gold-samples",
    }:
        return _handle_gold_v2_command(args, root, runtime)
    try:
        window = parse_window(args.window) if args.window else default_window(config)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    if args.all_smoke or args.group:
        group_name = "smoke" if args.all_smoke else args.group
        if group_name not in config.groups:
            print(f"Configuration error: unknown group {group_name}", file=sys.stderr)
            return 2
        source_ids = config.groups[group_name]
    elif args.source:
        if args.source not in config.sources:
            print(f"Configuration error: unknown source {args.source}", file=sys.stderr)
            return 2
        source_ids = [args.source]
    else:
        print("Choose --source, --group, or --all-smoke.", file=sys.stderr)
        return 2
    if len(source_ids) == 1:
        manifest = execute_source(
            config,
            config.sources[source_ids[0]],
            runtime,
            scenario=args.scenario,
            window=window,
            clock=Clock(),
            sleeper=Sleeper(),
            transport_mode=args.transport,
        )
        return _print_manifests([manifest])
    manifests = execute_many(config, source_ids, runtime, scenario=args.scenario, window=window, transport_mode=args.transport)
    return _print_manifests(manifests)


def _consolidated_metadata_summary(runtime: Path, summary: dict) -> dict:
    manifests = runtime / "bronze" / "manifests"

    def _coverage(name: str):
        path = manifests / name
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    tasks = summary.get("tasks") or []
    return {
        "run_id": summary.get("run_id"),
        "catalog_version": summary.get("catalog_version"),
        "mode": summary.get("mode"),
        "profile": summary.get("profile"),
        "scanner_capabilities": summary.get("scanner_capabilities"),
        "report_definitions_enabled": summary.get("report_definitions_enabled"),
        "semantic_model_definitions_enabled": summary.get("semantic_model_definitions_enabled"),
        "status_counts": summary.get("status_counts"),
        "report_definition_coverage": _coverage("report-definition-coverage.json"),
        "semantic_model_definition_coverage": _coverage("semantic-model-definition-coverage.json"),
        "source_outcomes": [
            {"source_id": task.get("source_id"), "resource_id": task.get("resource_id"), "status": task.get("status"), "detail": task.get("detail")}
            for task in tasks
            if task.get("source_id") in {"powerbi.workspace_scanner", "fabric.report_definition", "fabric.semantic_model_definition"}
        ],
        "limitations": [
            "Successful acquisition among attempted resources is not tenant-wide coverage.",
            "Decoded inspection is not Silver standardization.",
            "Raw expressions and definition payloads are excluded from this summary.",
        ],
    }


def _handle_gold_v2_command(args, root: Path, runtime: Path) -> int:
    from platform_intelligence.gold_v2.exploration import query
    from platform_intelligence.gold_v2.publication import PublicationError, publish_samples
    from platform_intelligence.gold_v2.runner import gold_current, transform
    from platform_intelligence.gold_v2 import SCHEMA_VERSION

    output_root = Path(getattr(args, "output", None) or getattr(args, "gold", None) or (root / "runtime" / "gold-v2")).resolve()
    silver_root = Path(getattr(args, "silver", None) or (root / "runtime" / "silver-v2")).resolve()
    baseline = getattr(args, "baseline", "kinfield-evidence-4")
    current = gold_current(output_root, baseline)
    if args.command == "transform-gold-v2":
        try:
            manifest = transform(
                root,
                silver_root,
                output_root,
                baseline,
                mode=getattr(args, "mode", "full"),
                fault=getattr(args, "fault", None),
                config_path=None if not getattr(args, "config", None) else Path(args.config),
            )
        except Exception as exc:
            print(f"Gold v2 transformation failed: {exc}", file=sys.stderr)
            return 1
        print(json.dumps({key: manifest[key] for key in manifest if key != "tables"}, indent=2, sort_keys=True))
        print(json.dumps({name: item["row_count"] for name, item in manifest["tables"].items()}, indent=2, sort_keys=True))
        return 0
    if args.command == "inspect-gold-v2":
        manifest_path = current / "manifest.json"
        if not manifest_path.is_file():
            print("Gold v2 output is missing. Run transform-gold-v2 first.", file=sys.stderr)
            return 2
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if args.table:
            print(json.dumps(manifest["tables"].get(args.table), indent=2, sort_keys=True))
        else:
            print(json.dumps(manifest, indent=2, sort_keys=True))
        return 0
    if args.command == "query-gold-v2":
        table_dir = current / "tables"
        if not table_dir.is_dir():
            print("Gold v2 tables are missing. Run transform-gold-v2 first.", file=sys.stderr)
            return 2
        rows = query(table_dir, args.sql)
        print(json.dumps(rows, indent=2, default=str))
        return 0
    if args.command == "publish-gold-samples":
        manifest_path = current / "manifest.json"
        if not manifest_path.is_file():
            print("Gold v2 output is missing. Run transform-gold-v2 first.", file=sys.stderr)
            return 2
        destination = Path(args.destination)
        if not destination.is_absolute():
            destination = root / destination
        try:
            published = publish_samples(current, destination, json.loads(manifest_path.read_text(encoding="utf-8")))
        except PublicationError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(json.dumps({"published_tables": len(published["tables"]), "destination": str(destination)}, indent=2))
        return 0
    return 2


def _handle_silver_v2_command(args, root: Path, runtime: Path) -> int:
    from platform_intelligence.silver_v2.context import TransformContext
    from platform_intelligence.silver_v2.contracts import load_contracts
    from platform_intelligence.silver_v2.exploration import query
    from platform_intelligence.silver_v2.publication import PublicationError, publish_samples
    from platform_intelligence.silver_v2.runner import plan, transform
    from platform_intelligence.silver_v2 import SCHEMA_VERSION

    if args.command == "validate-silver-contracts":
        contracts = load_contracts(root)
        print(f"Silver contracts {contracts['catalog'].get('schema_version')} are valid. {len(contracts['catalog']['tables'])} tables.")
        return 0
    output_root = Path(getattr(args, "output", None) or getattr(args, "silver", None) or (root / "runtime" / "silver-v2")).resolve()
    bronze = Path(getattr(args, "bronze", None) or runtime).resolve()
    baseline = getattr(args, "baseline", "kinfield-metadata-acquisition-1")
    current = output_root / baseline / SCHEMA_VERSION / "current"
    if args.command == "plan-silver-v2":
        context = TransformContext(root, bronze, output_root, baseline, getattr(args, "cutoff", None))
        print(json.dumps(plan(context), indent=2, sort_keys=True))
        return 0
    if args.command == "transform-silver-v2":
        context = TransformContext(
            root,
            bronze,
            output_root,
            baseline,
            getattr(args, "cutoff", None),
            mode=getattr(args, "mode", "full"),
        )
        try:
            manifest = transform(context)
        except Exception as exc:
            print(f"Silver v2 transformation failed: {exc}", file=sys.stderr)
            return 1
        print(json.dumps({key: manifest[key] for key in manifest if key != "tables"}, indent=2, sort_keys=True))
        print(json.dumps({name: item["row_count"] for name, item in manifest["tables"].items()}, indent=2, sort_keys=True))
        return 0
    if args.command == "inspect-silver-v2":
        manifest_path = current / "manifest.json"
        if not manifest_path.is_file():
            print("Silver v2 output is missing. Run transform-silver-v2 first.", file=sys.stderr)
            return 2
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if args.table:
            print(json.dumps(manifest["tables"].get(args.table), indent=2, sort_keys=True))
        else:
            print(json.dumps(manifest, indent=2, sort_keys=True))
        return 0
    if args.command == "query-silver-v2":
        table_dir = current / "tables"
        if not table_dir.is_dir():
            print("Silver v2 tables are missing. Run transform-silver-v2 first.", file=sys.stderr)
            return 2
        rows = query(table_dir, args.sql)
        print(json.dumps(rows, indent=2, default=str))
        return 0
    if args.command == "publish-silver-samples":
        manifest_path = current / "manifest.json"
        if not manifest_path.is_file():
            print("Silver v2 output is missing. Run transform-silver-v2 first.", file=sys.stderr)
            return 2
        destination = Path(args.destination)
        if not destination.is_absolute():
            destination = root / destination
        try:
            published = publish_samples(root, current / "tables", destination, json.loads(manifest_path.read_text(encoding="utf-8")))
        except PublicationError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(json.dumps({"published_tables": len(published["tables"]), "destination": str(destination)}, indent=2))
        return 0
    return 2


def _handle_bronze_command(args, runtime: Path) -> int:
    from platform_intelligence.bronze_layer import BronzeEvidenceLayer
    from platform_intelligence.bronze_legacy import import_legacy_bronze
    from platform_intelligence.bronze_observations import sanitized_observation
    from platform_intelligence.bronze_publication import export_samples, verify_samples

    layer = BronzeEvidenceLayer(runtime)
    if args.command == "inspect-bronze":
        stats = layer.storage_statistics()
        integrity = layer.verify()
        print(json.dumps({"storage": stats, "integrity_ok": integrity["ok"], "observations": integrity["observations"]}, indent=2, sort_keys=True))
        return 0 if integrity["ok"] else 1
    if args.command == "list-bronze-observations":
        rows = []
        for observation in layer.store.list_observations():
            if args.source and observation.get("source_id") != args.source:
                continue
            rows.append(
                {
                    "observation_id": observation["observation_id"],
                    "source_id": observation.get("source_id"),
                    "resource_id": observation.get("resource_id"),
                    "payload_id": (observation.get("response") or {}).get("payload_id"),
                    "completeness": (observation.get("outcome") or {}).get("completeness"),
                    "available": (observation.get("timing") or {}).get("evidence_availability_time"),
                }
            )
        print(json.dumps(rows, indent=2, sort_keys=True))
        return 0
    if args.command == "inspect-bronze-observation":
        print(json.dumps(sanitized_observation(layer.store.get_observation(args.observation)), indent=2, sort_keys=True))
        return 0
    if args.command == "inspect-bronze-run":
        print(json.dumps({"observation_ids": layer.select(run_id=args.run)["manifest"]["observation_ids"]}, indent=2, sort_keys=True))
        return 0
    if args.command == "inspect-bronze-resource":
        print(json.dumps({"observation_ids": layer.select(resource_id=args.resource)["manifest"]["observation_ids"]}, indent=2, sort_keys=True))
        return 0
    if args.command == "verify-bronze-integrity":
        result = layer.verify()
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["ok"] else 1
    if args.command == "inspect-bronze-storage":
        print(json.dumps(layer.storage_statistics(), indent=2, sort_keys=True))
        return 0
    if args.command == "select-bronze-evidence":
        selection = layer.select(cutoff=args.cutoff, source_id=args.source, resource_id=args.resource)
        print(json.dumps(selection["manifest"], indent=2, sort_keys=True))
        return 0
    if args.command == "replay-bronze-evidence":
        selection = layer.select(cutoff=args.cutoff, source_id=args.source, run_id=args.run)
        print(json.dumps(selection["manifest"], indent=2, sort_keys=True))
        return 0
    if args.command == "export-bronze-samples":
        manifest = export_samples(runtime, Path(args.destination), baseline_id=args.baseline)
        print(json.dumps(manifest, indent=2, sort_keys=True))
        return 0
    if args.command == "verify-bronze-samples":
        result = verify_samples(Path(args.destination))
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["ok"] else 1
    if args.command == "import-legacy-bronze":
        print(json.dumps(import_legacy_bronze(runtime), indent=2, sort_keys=True))
        return 0
    if args.command == "inspect-bronze-payload":
        if not args.restricted:
            print("Restricted payload inspection requires --restricted.", file=sys.stderr)
            return 2
        observation = layer.store.get_observation(args.observation)
        payload_id = (observation.get("response") or {}).get("payload_id")
        payload = layer.store.get_payload(payload_id)
        sys.stdout.buffer.write(payload)
        return 0
    return 2


def _handle_ingest_command(args, root: Path, runtime: Path) -> int:
    from datetime import datetime, timezone

    from platform_intelligence.auth import SimulatedAuthProvider
    from platform_intelligence.catalog_execution import load_executable_catalog
    from platform_intelligence.clock import FixedClock, RecordingSleeper
    from platform_intelligence.execution import build_client
    from platform_intelligence.ingest import IngestionEngine
    from platform_intelligence.tenant_state import generate_tenant_state

    if args.command == "inspect-sources":
        catalog = load_executable_catalog(root)
        profile = getattr(args, "profile", "core")
        for source in catalog["sources"]:
            execution = source["execution"]
            enabled = profile in execution.get("profiles", []) or (
                source.get("classification") == "supplementary" and source.get("lifecycle_status") == "current_executable"
            )
            print(f"{source['id']}\t{execution['strategy']}\t{execution['discovery_role']}\t{'enabled' if enabled else 'disabled'}")
        return 0
    if args.command == "inspect-dependencies":
        catalog = load_executable_catalog(root)
        for source in catalog["sources"]:
            if args.source and source["id"] != args.source:
                continue
            parents = ",".join((source.get("dependencies") or {}).get("depends_on") or []) or "-"
            print(f"{source['id']}\t{parents}\t{source['execution'].get('fanout')}")
        return 0
    if args.command == "run-de05-scenarios":
        sys.path.insert(0, str(root))
        from validation.run_de05_scenarios import main as scenario_main

        output = Path(args.output).resolve() if args.output else root / "runtime" / "de05"
        return scenario_main([str(root), str(output)])
    if args.command in {
        "inspect-bronze",
        "list-bronze-observations",
        "inspect-bronze-observation",
        "inspect-bronze-run",
        "inspect-bronze-resource",
        "verify-bronze-integrity",
        "inspect-bronze-storage",
        "select-bronze-evidence",
        "replay-bronze-evidence",
        "export-bronze-samples",
        "verify-bronze-samples",
        "import-legacy-bronze",
        "inspect-bronze-payload",
    }:
        return _handle_bronze_command(args, runtime)
    if args.command in {
        "validate-silver-contracts",
        "plan-silver-v2",
        "transform-silver-v2",
        "inspect-silver-v2",
        "query-silver-v2",
        "publish-silver-samples",
    }:
        return _handle_silver_v2_command(args, root, runtime)
    if args.command in {
        "transform-gold-v2",
        "inspect-gold-v2",
        "query-gold-v2",
        "publish-gold-samples",
    }:
        return _handle_gold_v2_command(args, root, runtime)
    if args.command == "run-de041e-scenarios":
        sys.path.insert(0, str(root))
        from validation.run_de041e_scenarios import main as scenario_main

        output = Path(args.output).resolve() if args.output else root / "runtime" / "e"
        return scenario_main([str(root), str(output)])
    if args.command == "run-de041d-scenarios":
        sys.path.insert(0, str(root))
        from validation.run_de041d_scenarios import main as scenario_main

        output = Path(args.output).resolve() if args.output else root / "runtime" / "d"
        return scenario_main([str(root), str(output)])
    if args.command == "run-de041c-scenarios":
        sys.path.insert(0, str(root))
        from validation.run_de041c_scenarios import main as scenario_main

        output = Path(args.output).resolve() if args.output else root / "runtime" / "c"
        return scenario_main([str(root), str(output)])
    if args.command == "run-de041b-scenarios":
        sys.path.insert(0, str(root))
        from validation.run_de041b_scenarios import main as scenario_main

        output = Path(args.output).resolve() if args.output else root / "runtime" / "de041b-scenarios"
        return scenario_main([str(root), str(output)])
    if args.command == "run-de04-scenarios":
        sys.path.insert(0, str(root))
        from validation.run_de04_scenarios import main as scenario_main

        output = Path(args.output).resolve() if args.output else root / "runtime" / "de04-scenarios"
        return scenario_main([str(root), str(output)])
    if args.command in {"inspect-run", "inspect-completeness", "inspect-scanner-coverage", "inspect-report-definitions", "inspect-semantic-model-definitions", "inspect-metadata-acquisition"}:
        path = runtime / "execution-state.json"
        if not path.is_file():
            print("No ingestion run state is available.", file=sys.stderr)
            return 2
        state = json.loads(path.read_text(encoding="utf-8"))
        payload = state.get("summary") or state
        if args.command == "inspect-completeness":
            payload = {"status": payload.get("status"), "status_counts": payload.get("status_counts"), "tasks": payload.get("tasks")}
        if args.command == "inspect-report-definitions":
            coverage_path = runtime / "bronze" / "manifests" / "report-definition-coverage.json"
            payload = {"coverage": json.loads(coverage_path.read_text(encoding="utf-8")) if coverage_path.is_file() else None}
        if args.command == "inspect-semantic-model-definitions":
            coverage_path = runtime / "bronze" / "manifests" / "semantic-model-definition-coverage.json"
            payload = {"coverage": json.loads(coverage_path.read_text(encoding="utf-8")) if coverage_path.is_file() else None}
        if args.command == "inspect-metadata-acquisition":
            payload = _consolidated_metadata_summary(runtime, payload)
        if args.command == "inspect-scanner-coverage":
            coverage_files = sorted((runtime / "bronze" / "manifests").glob("*-scanner-coverage.json"))
            payload = {
                "scanner_capabilities": payload.get("scanner_capabilities"),
                "scanner_capability_fingerprint": payload.get("scanner_capability_fingerprint"),
                "coverage": [json.loads(path.read_text(encoding="utf-8")) for path in coverage_files],
            }
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0
    if args.command == "inspect-task":
        path = runtime / "bronze" / "manifests" / f"{args.logical_id}.json"
        if not path.is_file():
            print("Task manifest is missing.", file=sys.stderr)
            return 2
        print(path.read_text(encoding="utf-8"))
        return 0
    if args.command == "inspect-checkpoints":
        folder = runtime / "checkpoints"
        if not folder.is_dir():
            print("No checkpoints are available.", file=sys.stderr)
            return 2
        for path in sorted(folder.glob("*.json")):
            print(path.read_text(encoding="utf-8"))
        return 0

    evaluation = datetime.fromisoformat(getattr(args, "evaluation_time", "2026-12-15T12:00:00Z").replace("Z", "+00:00"))
    if evaluation.tzinfo is None:
        evaluation = evaluation.replace(tzinfo=timezone.utc)
    clock = FixedClock(evaluation)
    profile = getattr(args, "profile", "core")
    preview = {"fabric.admin_items", "powerbi.admin_unused_artifacts"} if profile == "extended" else set()
    state_path = runtime / "tenant-state.json"
    if args.command == "demo-ingest" or not state_path.is_file():
        state = generate_tenant_state(size=getattr(args, "size", "small"), simulation_time=evaluation.strftime("%Y-%m-%dT%H:%M:%SZ"))
        runtime.mkdir(parents=True, exist_ok=True)
        state.save(state_path)
    else:
        from platform_intelligence.tenant_state import TenantState

        state = TenantState.load(state_path)
    auth = SimulatedAuthProvider(clock)
    client = build_client(root, tenant_state=state, auth=auth, preview_enabled=preview, executable=True)
    engine = IngestionEngine(
        root,
        runtime,
        client,
        profile=profile,
        clock=clock,
        sleeper=RecordingSleeper(),
        workers=getattr(args, "workers", 1),
        batch_size=getattr(args, "batch_size", None),
        evaluation_time=evaluation,
        report_definitions={"enabled": True} if getattr(args, "enable_report_definitions", False) else None,
        semantic_model_definitions={"enabled": True} if getattr(args, "enable_semantic_model_definitions", False) else None,
    )
    if args.command == "resume-ingest":
        result = engine.resume()
    elif args.command == "retry-failed":
        result = engine.retry_failed()
    else:
        window = None
        if getattr(args, "window", None):
            start_text, end_text = args.window.split(":", 1)
            window = (datetime.fromisoformat(start_text).date(), datetime.fromisoformat(end_text).date())
        source_ids = list(getattr(args, "source", []) or []) or None
        mode = getattr(args, "mode", "full")
        if args.command == "demo-ingest":
            mode = "full"
            source_ids = None
        dry_run = args.command == "plan-ingest"
        result = engine.execute(
            mode=mode,
            source_ids=source_ids,
            resource_ids=list(getattr(args, "resource", []) or []) or None,
            window=window,
            dry_run=dry_run,
        )
        if dry_run:
            print(json.dumps(result.summary, indent=2, sort_keys=True))
            return 0
    print(json.dumps({key: result.summary[key] for key in result.summary if key != "tasks"}, indent=2, sort_keys=True))
    return 0 if result.status in {"complete", "partial_success", "planned"} else 1
