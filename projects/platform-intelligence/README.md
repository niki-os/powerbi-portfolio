# Power BI & Fabric Platform Intelligence

Demonstration ingestion and analytical framework for a fictional platform-operations case study. Demonstration mode can use fixture replay or the tenant-state API simulator. New ingestion is catalog-driven and discovers tenant resources through simulated API calls. It does not connect to a Microsoft tenant, Fabric, Azure, or Databricks.

The framework persists original payloads in local Bronze storage, writes execution manifests, and keeps logical checkpoints. A deterministic generator produces the fictional Kinfield evidence set, and `replay` ingests that history through the same simulator. Silver and Gold rebuild KPI actuals from that Bronze history. The scoring engine then evaluates those actuals with `kinfield-score-1`. The public case study is [docs/platform-intelligence.html](../../docs/platform-intelligence.html). Platform Observability report pages are not part of this publication.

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
python -m platform_intelligence validate-catalog
python -m platform_intelligence generate-tenant-state
python -m platform_intelligence simulate-endpoint --source powerbi.capacities
python -m platform_intelligence run-demo-scenarios
python -m platform_intelligence plan-ingest --profile core --size demo
python -m platform_intelligence demo-ingest --profile core --size demo
python -m platform_intelligence ingest --mode incremental --profile core
python -m platform_intelligence run-de04-scenarios
python -m platform_intelligence sources
python -m platform_intelligence run --source powerbi.activity_events --window 2026-04-02:2026-04-03
python -m platform_intelligence run --group smoke
python -m platform_intelligence run --all-smoke
python -m platform_intelligence run --source powerbi.activity_events --scenario throttle_then_success
python -m generation.generate_evidence
python -m platform_intelligence validate-evidence
python -m platform_intelligence replay --runtime %TEMP%\kinfield-bronze-v2
python -m platform_intelligence recover-activity --runtime %TEMP%\kinfield-bronze-v2
python -m platform_intelligence run --source powerbi.activity_events --window 2026-04-02:2026-04-02 --scenario throttle_then_success
python -m pytest -q
python -m pip install -e ".[analytics]"
python -m platform_intelligence build-analytics --bronze <bronze-runtime> --output <analytics-output>
python validation/validate_analytics.py <analytics-output>
python -m platform_intelligence build-silver --bronze <bronze-runtime> --output <analytics-output>
python -m platform_intelligence validate-silver --output <analytics-output>
python -m platform_intelligence build-gold --output <analytics-output>
python -m platform_intelligence calculate-kpis --output <analytics-output>
python -m platform_intelligence inspect-coverage --output <analytics-output>
python -m platform_intelligence validate-analytics --output <analytics-output>
python -m platform_intelligence export-analytics --output <analytics-output> --export <csv-export>
python -m platform_intelligence validate-scoring-config
python -m platform_intelligence run-assessments --output <analytics-output>
python -m platform_intelligence run-assessment --output <analytics-output> --assessment-date 2026-12-15 --assessment-version kinfield-assessment-1
python -m platform_intelligence inspect-assessment --output <analytics-output>
python -m platform_intelligence inspect-subjects --output <analytics-output>
python -m platform_intelligence inspect-kpi-scores --output <analytics-output>
python -m platform_intelligence inspect-critical --output <analytics-output>
python -m platform_intelligence inspect-opportunities --output <analytics-output> --assessment-date 2026-12-15
python -m platform_intelligence validate-scoring --output <analytics-output>
python -m platform_intelligence reproduce-assessment --output <analytics-output> --config config/scoring/kinfield-score-1.json
python -m platform_intelligence export-scoring --output <analytics-output> --export <csv-export>
python powerbi/export_gold.py --analytics <analytics-output> --export sample-data
```

`generate` writes `fixtures/kinfield/` as `kinfield-evidence-4`. The large fixture files are gitignored and are reproduced from `generation/` plus `config/demonstration.json`. Evidence-1, evidence-2, and evidence-3 manifests remain in `fixtures/kinfield/history/`. The evidence-2 and evidence-3 generator snapshots remain in `generation/history/`. `replay` sends those fixtures through the simulator. It is a full-history walk: every snapshot date is requested on its own, and activity is requested in monthly windows with 15 Aug left as a gap. `recover-activity` then ingests the recovered 15 Aug extract. An incremental rerun is different. It continues from the committed watermark and re-reads the overlap day.

Smoke commands continue to use `fixtures/smoke/` and do not require the Kinfield fixtures.

On this project, evidence-2 generation took about 22 seconds. The full historical replay wrote 4,423 manifests in about 3.5 minutes. Recovery added the 15 Aug extract. The analytical rebuild wrote 176 KPI rows. Those outputs stay in the runtime directory you pass. They are not committed.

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
config/             source registry, runtime settings, demonstration seeds, scoring policy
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

Included in DE-04: catalog-driven ingestion, tenant discovery, fan-out, incremental processing, recovery, rate limiting, bounded concurrency, and Core and Extended demonstration profiles.

Included in the analytical phase: Silver tables, Gold actuals for the 22 KPIs, historical recovery and restatement, and independent actual validation.

Included in the scoring phase: KPI scores, subject scores, platform scores, letter grades, critical conditions, and improvement opportunities.

Included in the semantic-model phase: a PBIP import model, official measures, diagnostic measures, and disconnected scenario measures. Not included: the seven report pages.

Open `PlatformIntelligence.pbip` after generating `sample-data` and setting `DataFolder`. See `powerbi/README.md`.

See `docs/architecture.md` for the ingestion design, `docs/analytical-model.md` for Silver and Gold, `docs/inventory-hygiene-architecture.md` for Inventory Hygiene diagnostics, `docs/scoring-methodology.md` for scoring, and `PROVENANCE.md` for documentation sources.
