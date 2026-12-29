# DE-03 demonstration guide

Run these commands from `projects/platform-intelligence`. Demonstration mode requires no Microsoft tenant, service principal, database, Fabric capacity, Databricks, Azure storage, or paid infrastructure.

## Install

```text
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e ".[dev]"
```

Demonstration ingestion still runs from the standard library. `httpx` and `azure-identity` are enterprise extras used by HTTP transport tests and future enterprise authentication.

## Commands

```text
python -m platform_intelligence validate-catalog
python -m platform_intelligence generate-tenant-state --output runtime\tenant-state.json
python -m platform_intelligence simulate-endpoint --source powerbi.capacities
python -m platform_intelligence simulate-endpoint --source graph.users
python -m platform_intelligence run --source powerbi.activity_events --window 2026-12-15:2026-12-15 --transport tenant-state --runtime runtime\de03-activity
python -m platform_intelligence run-demo-scenarios --output runtime\de03-scenarios
python -m pytest -q tests/unit/test_communication.py
python -m platform_intelligence replay --runtime %TEMP%\kinfield-bronze-v2
```

Default `run` still uses fixture replay so existing smoke tests and evidence-4 remain available. `--transport tenant-state` uses the new simulator.

## Example results from this phase

`run-demo-scenarios` reported:

```text
{"passed": true, "scenarios": {"A": true, "B": true, "C": true, "D": true, "E": true, "F": true, "G": true, "H": true, "I": true, "J": true, "K": true}}
```

Scenario A retrieved and persisted 6 activity events across 3 pages for 15 December 2026. Scenario I called `http://127.0.0.1` through the HTTP transport. No Microsoft host was contacted.

Sanitized scenario evidence is stored in [evidence/de03-scenario-results.json](evidence/de03-scenario-results.json).

## Enterprise configuration later

An authorized administrator would set the enterprise environment variables, select enterprise mode explicitly, and supply a service principal credential. DE-03 does not perform that live configuration.
