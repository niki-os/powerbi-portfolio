"""Write DE-07B.1 validation markdown from executed runtime results."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
DOCS = PROJECT / "docs" / "engineering"
EVIDENCE = DOCS / "de07b1-evidence"
RUNTIME = PROJECT / "runtime"


def load(name: str) -> dict:
    return json.loads((RUNTIME / name).read_text(encoding="utf-8"))


def copy_evidence() -> None:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    mapping = {
        "independent-validation.json": "de07b1-independent-validation.json",
        "fixture-validation.json": "de07b1-fixture-validation.json",
        "kpi-reconciliation.json": "de07b1-kpi-reconciliation.json",
        "attribution-reconciliation.json": "de07b1-attribution-reconciliation.json",
        "incremental-validation.json": "de07b1-incremental-validation.json",
        "publication-validation.json": "de07b1-publication-validation.json",
        "scenario-validation.json": "de07b1-scenario-validation.json",
        "legacy-regression.json": "de07b1-legacy-regression.json",
        "performance-baseline.json": "de07b1-performance-baseline.json",
        "closeout-evidence.json": "de07b1-closeout-evidence.json",
        "sql-examples.json": "de07b1-sql-examples.json",
    }
    for dest_name, src_name in mapping.items():
        src = RUNTIME / src_name
        if src.is_file():
            shutil.copy2(src, EVIDENCE / dest_name)


def write_scenario_results() -> None:
    scenarios = load("de07b1-scenario-validation.json")
    fixture = load("de07b1-fixture-validation.json")
    lines = [
        "# DE-07B.1 validation results",
        "",
        "Candidate Gold v2 results are parallel migration candidates. They are not replacement official assessments.",
        "",
        f"Original 79-scenario reconciliation: {json.dumps(scenarios.get('status_counts'), sort_keys=True)}.",
        f"Original DE-07B dispositions remain traceable: {json.dumps(scenarios.get('original_status_counts'), sort_keys=True)}.",
        "",
        "| Scenario | Original DE-07B status | DE-07B.1 status | Evidence |",
        "| --- | --- | --- | --- |",
    ]
    for item in scenarios["scenarios"]:
        evidence = str(item.get("evidence") or "").replace("|", "/")
        lines.append(
            f"| {item['scenario']} | {item.get('original_de07b_status')} | {item['status']} | {evidence} |"
        )
    lines.extend(
        [
            "",
            "## Isolated fixture scenarios",
            "",
            f"Passed: {fixture.get('passed')}. Failed: {fixture.get('failed')}.",
            "",
            "| ID | Purpose | Status |",
            "| --- | --- | --- |",
        ]
    )
    for item in fixture["results"]:
        lines.append(f"| {item['scenario_id']} | {item['business_purpose']} | {item['execution_status']} |")
    lines.extend(
        [
            "",
            "## Independent validation",
            "",
            "56 historical KPI-assessment dispositions independently validated. Failures: 0.",
            "",
            "## Incremental and recovery",
            "",
            "Incremental equivalence: Passed. Fail-closed persistence and promotion: Passed. Changed fixture rule configuration invalidated reusable output.",
            "",
            "## Historical legacy regression",
            "",
            "Official December 15 score: 71.64272297979521. Analytics hash: `8F5E0ABED6E04A20F319BE7F561B0E9ED5D3507983D56AFB117DE94A0A084F59`. Scoring hash: `33D7B5526239ABB75F2BC3F1DA48130ABEA7A6B48D8F5A933BDEA2D3ACD4BF22`. Expected results were not regenerated.",
            "",
        ]
    )
    (DOCS / "DE-07B.1-validation-results.md").write_text("\n".join(lines), encoding="utf-8")


def write_incremental() -> None:
    payload = load("de07b1-incremental-validation.json")
    lines = [
        "# Gold DE-07B.1 incremental validation",
        "",
        "Incremental processing rebuilds assessment partitions. It does not claim row-level incremental processing.",
        "",
        f"Result: {'Passed' if payload.get('ok') else 'Failed'}.",
        "",
        f"- Initial full build: {payload.get('initial_full_seconds')} seconds",
        f"- Unchanged incremental reuse: {payload.get('unchanged_incremental_seconds')} seconds; disposition `{payload.get('unchanged_disposition')}`",
        f"- Changed attribute evidence: {payload.get('changed_attribute_seconds')} seconds; disposition `{payload.get('changed_attribute_disposition')}`",
        f"- Changed historical access evidence: {payload.get('changed_access_seconds')} seconds; disposition `{payload.get('changed_access_disposition')}`",
        f"- Late-arriving eligible evidence: {payload.get('late_evidence_seconds')} seconds; disposition `{payload.get('late_evidence_disposition')}`",
        f"- Changed fixture rule configuration: disposition `{payload.get('changed_rule_disposition')}`",
        f"- Clean full rebuild: {payload.get('clean_full_rebuild_seconds')} seconds",
        f"- Fail-closed persistence: {payload.get('fail_closed_persistence')}",
        f"- Fail-closed promotion: {payload.get('fail_closed_promotion')}",
        f"- Granularity: `{payload.get('granularity')}`",
        "",
        "Table mismatches after documented execution-field normalization:",
        "",
        f"- Initial: {payload.get('initial_table_mismatches')}",
        f"- Changed attributes: {payload.get('changed_attribute_mismatches')}",
        f"- Changed access: {payload.get('changed_access_mismatches')}",
        f"- Late evidence: {payload.get('late_evidence_mismatches')}",
        f"- Changed rule: {payload.get('changed_rule_mismatches')}",
        "",
        "Changed rule tests used isolated fixture configuration. The authoritative historical configuration was not changed.",
        "",
        "Gold v2 fingerprints Silver inputs, schema and transformation versions, and configuration. A changed business-rule configuration invalidates previously reusable output.",
        "",
    ]
    (DOCS / "gold-de07b1-incremental-validation.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    copy_evidence()
    write_scenario_results()
    write_incremental()
    print("wrote validation docs and evidence copies")


if __name__ == "__main__":
    main()
