"""Independent scoring checks. Does not import production scoring functions."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from reference_scoring import (
    curve_score,
    expected_conditions,
    expected_kpi_score,
    expected_platforms,
    expected_subjects,
    grade_for,
    load_config,
    rows,
)


def close(left, right) -> bool:
    if left is None or right is None:
        return left is None and right is None
    return abs(float(left) - float(right)) <= 1e-9


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    output = Path(args[0]) if args else Path("runtime") / "analytics"
    project = Path(__file__).resolve().parents[1]
    config = load_config(project)
    gold = output / "gold"
    silver = output / "silver"
    failures = []
    checks = 0

    curves = {row["curve_id"]: row for row in config["curves"]}
    boundary_cases = []
    for curve in config["curves"]:
        points = curve["points"]
        samples = [points[0][0] - 1 if curve["input_unit"] != "ratio" else max(0.0, points[0][0] - 0.01)]
        samples.extend(point[0] for point in points)
        samples.append((points[0][0] + points[1][0]) / 2)
        samples.append(points[-1][0] + (1 if curve["input_unit"] != "ratio" else 0.01))
        for sample in samples:
            expected = curve_score(sample, curve)
            checks += 1
            if expected < 0 or expected > 100:
                failures.append(f"{curve['curve_id']} produced {expected} for {sample}")
            boundary_cases.append({"curve_id": curve["curve_id"], "input": sample, "expected_score": expected})
        for point in points:
            checks += 1
            if curve_score(point[0], curve) != point[1]:
                failures.append(f"{curve['curve_id']} missed exact point {point}")

    for score, grade in [(90, "A"), (89.999, "B"), (80, "B"), (79.999, "C"), (70, "C"), (69.999, "D"), (60, "D"), (59.999, "F"), (79, "C")]:
        checks += 1
        if grade_for(score, config) != grade:
            failures.append(f"grade boundary {score} expected {grade}")

    actuals = rows(gold / "FactAssessmentKPI.parquet")
    scores = rows(gold / "FactAssessmentKPIScore.parquet")
    subjects = rows(gold / "FactAssessmentSubject.parquet")
    platforms = rows(gold / "FactAssessmentPlatform.parquet")
    conditions = rows(gold / "FactCriticalCondition.parquet")
    opportunities = rows(gold / "FactImprovementOpportunity.parquet")
    assessments = rows(gold / "DimAssessment.parquet")

    if len(actuals) != 176:
        failures.append(f"analytical actuals changed count: {len(actuals)}")
    if len(scores) != 176:
        failures.append(f"expected 176 KPI score rows, found {len(scores)}")
    if len(subjects) != 48:
        failures.append(f"expected 48 subject rows, found {len(subjects)}")
    if len(platforms) != 8:
        failures.append(f"expected 8 platform rows, found {len(platforms)}")
    if len(conditions) != 32:
        failures.append(f"expected 32 critical-condition rows, found {len(conditions)}")

    score_index = {(row["assessment_date"], row["assessment_version"], row["kpi_id"]): row for row in scores}
    expected_kpis = []
    for actual in actuals:
        expected = expected_kpi_score(actual, config)
        produced = score_index.get((actual["assessment_date"], actual["assessment_version"], actual["kpi_id"]))
        checks += 1
        if produced is None:
            failures.append(f"missing score for {actual['kpi_id']} {actual['assessment_date']} {actual['assessment_version']}")
            continue
        if produced["scoring_eligibility"] != expected["scoring_eligibility"]:
            failures.append(f"eligibility mismatch {actual['kpi_id']} {actual['assessment_date']}")
        if not close(produced.get("kpi_score"), expected["kpi_score"]):
            failures.append(f"score mismatch {actual['kpi_id']} {actual['assessment_date']} {produced.get('kpi_score')} != {expected['kpi_score']}")
        if produced.get("actual_value") != actual.get("actual_value"):
            failures.append(f"actual changed for {actual['kpi_id']} {actual['assessment_date']}")
        expected_kpis.append(
            {
                "assessment_date": actual["assessment_date"],
                "assessment_version": actual["assessment_version"],
                "kpi_id": actual["kpi_id"],
                "actual_value": actual.get("actual_value"),
                "scoring_eligibility": expected["scoring_eligibility"],
                "scoring_input_value": expected["scoring_input_value"],
                "expected_score": expected["kpi_score"],
            }
        )

    independent_kpi_rows = []
    catalog = {item["kpi_id"]: item for item in config["kpis"]}
    for actual in actuals:
        expected = expected_kpi_score(actual, config)
        independent_kpi_rows.append(
            {
                "assessment_date": actual["assessment_date"],
                "assessment_version": actual["assessment_version"],
                "kpi_id": actual["kpi_id"],
                "subject_id": catalog[actual["kpi_id"]]["subject_id"],
                "scoring_eligibility": expected["scoring_eligibility"],
                "kpi_score": expected["kpi_score"],
                "relative_kpi_weight": 1,
            }
        )
    expected_subject_rows = expected_subjects(independent_kpi_rows, config)
    subject_index = {(row["assessment_date"], row["assessment_version"], row["subject_id"]): row for row in subjects}
    for expected in expected_subject_rows:
        produced = subject_index[(expected["assessment_date"], expected["assessment_version"], expected["subject_id"])]
        checks += 1
        if produced["assessment_status"] != expected["assessment_status"]:
            failures.append(f"subject status mismatch {expected}")
        if not close(produced.get("official_subject_score"), expected["official_subject_score"]):
            failures.append(f"subject score mismatch {expected['subject_id']} {expected['assessment_date']}")
        if expected["assessment_status"] != "complete":
            if not close(produced.get("possible_lower_bound"), expected["possible_lower_bound"]) or not close(produced.get("possible_upper_bound"), expected["possible_upper_bound"]):
                failures.append(f"subject bound mismatch {expected['subject_id']} {expected['assessment_date']}")
            if produced.get("possible_lower_bound") is not None and produced["possible_lower_bound"] > produced["possible_upper_bound"]:
                failures.append("subject lower bound exceeds upper bound")

    expected_condition_rows = expected_conditions(silver, assessments, config)
    condition_index = {(row["assessment_date"], row["assessment_version"], row["condition_id"]): row for row in conditions}
    for expected in expected_condition_rows:
        produced = condition_index[(expected["assessment_date"], expected["assessment_version"], expected["condition_id"])]
        checks += 1
        if produced["trigger_status"] != expected["trigger_status"]:
            failures.append(
                f"critical mismatch {expected['condition_id']} {expected['assessment_date']} {expected['assessment_version']}: "
                f"{produced['trigger_status']} != {expected['trigger_status']}"
            )

    expected_platform_rows = expected_platforms(expected_subject_rows, expected_condition_rows, config)
    platform_index = {(row["assessment_date"], row["assessment_version"]): row for row in platforms}
    for expected in expected_platform_rows:
        produced = platform_index[(expected["assessment_date"], expected["assessment_version"])]
        checks += 1
        for field in ("uncapped_platform_score", "official_platform_score", "possible_lower_bound", "possible_upper_bound"):
            if not close(produced.get(field), expected.get(field)):
                failures.append(f"platform {field} mismatch {expected['assessment_date']} {produced.get(field)} != {expected.get(field)}")
        if produced.get("official_grade") != expected.get("official_grade"):
            failures.append(f"grade mismatch {expected['assessment_date']}")
        if produced.get("official_platform_score") is None and produced.get("official_grade") is not None:
            failures.append("incomplete assessment received a grade")

    july = condition_index[("2026-07-31", "kinfield-assessment-1", "unauthorized_guest_administrator")]
    august = condition_index[("2026-08-31", "kinfield-assessment-1", "significant_production_gateway_outage")]
    november_reject = condition_index[("2026-11-30", "kinfield-assessment-1", "excessive_rejected_capacity_operations")]
    november_sev = condition_index[("2026-11-30", "kinfield-assessment-1", "open_severity_1_incident")]
    december_sev = condition_index[("2026-12-15", "kinfield-assessment-1", "open_severity_1_incident")]
    checks += 5
    if july["trigger_status"] != "triggered":
        failures.append("July unauthorized guest administrator was not retained")
    if august["trigger_status"] != "triggered":
        failures.append("August gateway outage was not retained")
    if november_reject["trigger_status"] != "triggered" or november_sev["trigger_status"] != "triggered":
        failures.append("November critical conditions were not retained")
    if december_sev["trigger_status"] != "not_triggered":
        failures.append("December severity-1 resolution was not reflected")

    opportunity_keys = {(row["assessment_date"], row["assessment_version"], row.get("kpi_id"), row["scenario_kind"]) for row in opportunities}
    scored = [row for row in scores if row["scoring_eligibility"] == "scored"]
    checks += 1
    if len([row for row in opportunities if row["scenario_kind"] == "kpi_improvement"]) != len(scored):
        failures.append("improvement opportunities do not match scored KPI count")

    contract = {
        "configuration_id": config["configuration_id"],
        "boundary_cases": boundary_cases,
        "grade_boundaries": [
            {"score": 90, "grade": "A"},
            {"score": 89.999, "grade": "B"},
            {"score": 80, "grade": "B"},
            {"score": 79.999, "grade": "C"},
            {"score": 70, "grade": "C"},
            {"score": 69.999, "grade": "D"},
            {"score": 60, "grade": "D"},
            {"score": 59.999, "grade": "F"},
        ],
        "kpi_scores": expected_kpis,
        "subject_scores": expected_subject_rows,
        "platform_scores": expected_platform_rows,
        "critical_conditions": expected_condition_rows,
        "august_reconciliation": {
            "original": {"official_eligible": 13, "insufficient": 8, "available_not_official": 1, "kpi": "elevated_access_sprawl"},
            "restated": {"official_eligible": 19, "insufficient": 2, "available_not_official": 1, "kpi": "elevated_access_sprawl"},
            "finding": "reporting_omission",
        },
    }
    (project / "validation" / "expected_scoring.json").write_text(json.dumps(contract, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    result_lines = [
        "# Scoring validation results",
        "",
        "The independent checker reads Gold actuals, Silver critical evidence, and `config/scoring/kinfield-score-1.json`. It does not import production scoring functions.",
        "",
        f"| Measure | Result |",
        f"| --- | --- |",
        f"| Checks executed | {checks} |",
        f"| Failures | {len(failures)} |",
        f"| KPI score rows | {len(scores)} |",
        f"| Subject rows | {len(subjects)} |",
        f"| Platform rows | {len(platforms)} |",
        f"| Critical-condition rows | {len(conditions)} |",
        f"| Improvement-opportunity rows | {len(opportunities)} |",
        "",
    ]
    if failures:
        result_lines.append("## Failures")
        result_lines.extend(f"- {item}" for item in failures)
    else:
        result_lines.append("All executed scoring checks matched the independent reference.")
    (project / "validation" / "scoring-validation-results.md").write_text("\n".join(result_lines) + "\n", encoding="utf-8")

    if failures:
        print(f"{len(failures)} scoring validation failure(s).")
        for item in failures[:30]:
            print(item)
        return 1
    print(f"Scoring validation passed. checks={checks}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
