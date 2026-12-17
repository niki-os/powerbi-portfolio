# Power BI & Fabric Platform Intelligence

Demonstration ingestion framework for a fictional platform-operations case study. This phase reads API-shaped fixtures through a simulator and original supplementary files. It does not connect to a Microsoft tenant, Fabric, Azure, or Databricks.

The framework persists original payloads in local Bronze storage, writes execution manifests, and keeps logical checkpoints. Later phases can add the Kinfield evidence set, transformations, and reporting. Those phases are not implemented here.

## Install

Python 3.11 or newer is required. From this directory:

```text
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e ".[dev]"
```

On this machine the Store `python` alias is not the interpreter. The verified interpreter used for development is Python 3.12.10.

No Microsoft credentials, tenant, or cloud resource is required. If `python` on Windows opens the Store alias, invoke the installed Python 3.11+ interpreter directly.

## Commands

Run these from `projects/platform-intelligence`.

```text
python -m platform_intelligence validate-config
python -m platform_intelligence sources
python -m platform_intelligence run --source powerbi.activity_events --window 2026-04-02:2026-04-03
python -m platform_intelligence run --group smoke
python -m platform_intelligence run --all-smoke
python -m platform_intelligence run --source powerbi.activity_events --scenario throttle_then_success
```

`--project` selects the project directory when the current directory is somewhere else. `--runtime` selects where Bronze, checkpoints, and logs are written. Either flag may be placed before or after the subcommand. The default runtime directory is `runtime/`, and it is gitignored.

Exit codes:

| Code | Meaning |
| --- | --- |
| 0 | Every selected source completed, including a successful empty extraction or a logical duplicate. |
| 1 | At least one selected source was incomplete, partial, quarantined, or missing. |
| 2 | The configuration or the command arguments are invalid. |

A failure in one source does not stop the rest of a group.

## Layout

```text
config/          source registry and runtime settings
src/             ingestion, simulator, storage, and CLI
fixtures/smoke/  small deterministic fixtures
tests/           unit and integration tests
docs/            architecture, catalog, and contracts
runtime/         generated Bronze, checkpoints, and logs
```

## Scope of this phase

Included: source registry, simulated API extraction, supplementary file intake, Bronze persistence, manifests, checkpoints, logs, and tests.

Not included: Silver transformations, Gold tables, KPI calculations, subject or platform scores, a semantic model, and report pages.

See `docs/architecture.md` for the ingestion design and `PROVENANCE.md` for documentation sources.
