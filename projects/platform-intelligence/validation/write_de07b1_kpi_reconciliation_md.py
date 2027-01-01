"""Write the DE-07B.1 KPI reconciliation markdown from executed results."""

from __future__ import annotations

import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SRC = PROJECT / "runtime" / "de07b1-kpi-reconciliation.json"
DEST = PROJECT / "docs" / "engineering" / "gold-de07b1-kpi-reconciliation-results.md"


def main() -> None:
    payload = json.loads(SRC.read_text(encoding="utf-8"))
    lines = [
        "# Gold DE-07B.1 KPI reconciliation results",
        "",
        "Candidate Gold v2 results are parallel migration candidates. They are not replacement official assessments.",
        "",
        f"Independent match: {payload.get('ok')}. Result count: {payload.get('result_count')}.",
        "",
        f"Disposition counts: {json.dumps(payload.get('disposition_counts'), sort_keys=True)}.",
        "",
        "| Assessment | KPI | Legacy num | Starting num | Corrected num | Legacy den | Starting den | Corrected den | Legacy actual | Starting actual | Corrected actual | Legacy status | Starting status | Corrected status | Independent | Disposition |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in payload["matrix"]:
        lines.append(
            "| {assessment} | {kpi_id} | {legacy_numerator} | {starting_numerator} | {corrected_numerator} | {legacy_denominator} | {starting_denominator} | {corrected_denominator} | {legacy_actual} | {starting_actual} | {corrected_actual} | {legacy_status} | {starting_status} | {corrected_status} | {independent} | {disposition} |".format(
                independent="Passed" if row.get("independent_match") else "Failed",
                **row,
            )
        )
    lines.extend(
        [
            "",
            "August governance differences versus starting DE-07B are corrected historical selection. Official eligibility now follows assessment-confirmed access evidence.",
            "",
            "Elevated access sprawl numeric results match legacy Gold. Gold v2 records evidence status `insufficient` because one shared workspace lacks assessment-confirmed access. Legacy Gold records `available` with `official_eligible=false`. Official eligibility agrees.",
            "",
        ]
    )
    DEST.write_text("\n".join(lines), encoding="utf-8")
    print(DEST)


if __name__ == "__main__":
    main()
