"""Local commands for the demonstration ingestion framework."""

from __future__ import annotations

import argparse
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
    sub.add_parser("generate", help="Generate the deterministic Kinfield evidence fixtures.")
    sub.add_parser("validate-evidence", help="Check generated Kinfield evidence without calculating KPIs.")
    replay = sub.add_parser("replay", help="Ingest Kinfield history through the simulator.")
    replay.add_argument("--profile", default="kinfield", choices=["kinfield"], help="Evidence profile.")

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
        )
        return _print_manifests([manifest])
    manifests = execute_many(config, source_ids, runtime, scenario=args.scenario, window=window)
    return _print_manifests(manifests)
