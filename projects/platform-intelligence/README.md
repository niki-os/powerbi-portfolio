# Power BI & Fabric Platform Intelligence

Demonstration ingestion framework for a fictional platform-operations case study. This phase reads API-shaped fixtures through a simulator and original supplementary files. It does not connect to a Microsoft tenant, Fabric, Azure, or Databricks.

The framework persists original payloads in local Bronze storage, writes execution manifests, and keeps logical checkpoints. A deterministic generator produces the fictional Kinfield evidence set, and `replay` ingests that history through the same simulator. Silver transformations, scoring, and reporting are not implemented here.

## Install

Python 3.11 or newer is required. From this directory:

```text
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e ".[dev]"
```

No Microsoft credentials, tenant, or cloud resource is required. If `python` on Windows opens the Store alias, invoke an installed Python 3.11+ interpreter directly. Development of this phase used Python 3.12.10.

## Commands

Run these from `projects/platform-intelligence`.

```text
python -m platform_intelligence validate-config
python -m platform_intelligence sources
python -m platform_intelligence run --source powerbi.activity_events --window 2026-04-02:2026-04-03
python -m platform_intelligence run --group smoke
python -m platform_intelligence run --all-smoke
python -m platform_intelligence run --source powerbi.activity_events --scenario throttle_then_success
python -m generation.generate_evidence
python -m platform_intelligence validate-evidence
python -m platform_intelligence replay --runtime %TEMP%\kinfield-bronze
python -m platform_intelligence run --source powerbi.activity_events --window 2026-04-02:2026-04-02 --scenario throttle_then_success
python -m pytest -q
```

`generate` writes `fixtures/kinfield/`. The large fixture files are gitignored and are reproduced from `generation/` plus `config/demonstration.json`. `replay` sends those fixtures through the simulator. It is a full-history walk: every snapshot date is requested on its own, and activity is requested in monthly windows with 15 Aug left as a gap. An incremental rerun is different. It continues from the committed watermark and re-reads the overlap day.

Smoke commands continue to use `fixtures/smoke/` and do not require the Kinfield fixtures.

On this project, generation took about 20 seconds and wrote 25.7 MB of fixtures. The full historical replay wrote 4,180 manifests in about 4.6 minutes and about 42 MB of Bronze. Those outputs stay in the runtime directory you pass. They are not committed.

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
config/             source registry, runtime settings, demonstration seeds
generation/         deterministic Kinfield evidence generator
fixtures/smoke/     small deterministic fixtures
fixtures/kinfield/  generated evidence (large files are gitignored)
fixtures/validation/ isolated boundary fixtures, not canonical history
validation/         independent evidence checks
src/                ingestion, simulator, storage, and CLI
tests/              unit and integration tests
docs/               architecture, catalog, contracts, and scenario coverage
runtime/            generated Bronze, checkpoints, and logs
```

## Scope of this phase

Included: source registry, simulated API extraction, supplementary file intake, Bronze persistence, manifests, checkpoints, logs, and tests.

Not included: Silver transformations, Gold tables, KPI calculations, subject or platform scores, a semantic model, and report pages.

See `docs/architecture.md` for the ingestion design and `PROVENANCE.md` for documentation sources.
