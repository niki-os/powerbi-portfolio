"""Run historical assessments from Gold actuals and Silver critical evidence."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.scoring.config import load_scoring_config
from platform_intelligence.scoring.critical_conditions import evaluate_conditions
from platform_intelligence.scoring.kpi_scores import score_kpis
from platform_intelligence.scoring.opportunities import improvement_opportunities
from platform_intelligence.scoring.persistence import persist_scoring
from platform_intelligence.scoring.platform_scores import score_platforms
from platform_intelligence.scoring.subject_scores import score_subjects


def _rows(path: Path) -> list[dict]:
    table = pq.read_table(path)
    if table.num_rows == 0 or table.column_names == ["_empty"]:
        return []
    return table.to_pylist()


def run_assessments(
    project_root: Path,
    analytics_dir: Path,
    config_path: Path | None = None,
    assessment_date: str | None = None,
    assessment_version: str | None = None,
    official: bool = True,
) -> dict:
    started = time.perf_counter()
    config = load_scoring_config(config_path or project_root / "config" / "scoring" / "kinfield-score-1.json")
    gold = analytics_dir / "gold"
    silver = analytics_dir / "silver"
    destination = gold if official and config["configuration_id"] == "kinfield-score-1" else gold / "scoring-alternative" / config["configuration_id"]
    actuals = _rows(gold / "FactAssessmentKPI.parquet")
    contributions = _rows(gold / "FactKPIContribution.parquet")
    assessments = _rows(gold / "DimAssessment.parquet")
    selected_actuals = actuals
    selected_assessments = assessments
    selected_contributions = contributions
    if assessment_date:
        selected_actuals = [row for row in selected_actuals if row["assessment_date"] == assessment_date]
        selected_assessments = [row for row in selected_assessments if row["assessment_date"] == assessment_date]
        selected_contributions = [row for row in selected_contributions if row["assessment_date"] == assessment_date]
    if assessment_version:
        selected_actuals = [row for row in selected_actuals if row["assessment_version"] == assessment_version]
        selected_assessments = [row for row in selected_assessments if row["assessment_version"] == assessment_version]
        selected_contributions = [row for row in selected_contributions if row["assessment_version"] == assessment_version]
    if not selected_actuals:
        raise FileNotFoundError("No Gold KPI actuals matched the requested assessment.")
    actuals = selected_actuals
    assessments = selected_assessments
    contributions = selected_contributions
    kpi_scores = score_kpis(actuals, config)
    subjects = score_subjects(kpi_scores, config)
    conditions = evaluate_conditions(silver, assessments, config)
    platforms = score_platforms(subjects, conditions, config)
    opportunities = improvement_opportunities(kpi_scores, subjects, platforms, conditions, contributions, config)
    analytics_config = json.loads((project_root / "config" / "analytics.json").read_text(encoding="utf-8"))
    publication = {
        "evidence_generation_version": analytics_config.get("evidence_generation_version"),
        "scoring_run_id": f"{config['configuration_id']}|{analytics_config.get('evidence_generation_version')}",
        "simulated_publication_time": analytics_config.get("publication_time"),
        "official_configuration": official and config["configuration_id"] == "kinfield-score-1",
    }
    tables = {
        "FactAssessmentKPIScore": kpi_scores,
        "FactAssessmentSubject": subjects,
        "FactAssessmentPlatform": platforms,
        "FactCriticalCondition": conditions,
        "FactImprovementOpportunity": opportunities,
    }
    if assessment_date or assessment_version:
        tables = _merge_existing(destination, tables)
        kpi_scores = tables["FactAssessmentKPIScore"]
        subjects = tables["FactAssessmentSubject"]
        platforms = tables["FactAssessmentPlatform"]
        conditions = tables["FactCriticalCondition"]
        opportunities = tables["FactImprovementOpportunity"]
    manifest = persist_scoring(destination, config, tables, publication)
    matrix = []
    for row in platforms:
        matrix.append(
            {
                "assessment_date": row["assessment_date"],
                "assessment_version": row["assessment_version"],
                "uncapped_platform_score": row["uncapped_platform_score"],
                "official_platform_score": row["official_platform_score"],
                "official_grade": row["official_grade"],
                "applicable_critical_cap": row["applicable_critical_cap"],
                "assessment_completeness": row["assessment_completeness"],
                "weighted_evidence_coverage": row["weighted_evidence_coverage"],
                "possible_lower_bound": row["possible_lower_bound"],
                "possible_upper_bound": row["possible_upper_bound"],
                "confirmed_critical_conditions": row["confirmed_critical_conditions"],
                "unevaluated_critical_conditions": row["unevaluated_critical_conditions"],
            }
        )
    (destination / "platform-assessment-matrix.json").write_text(json.dumps(matrix, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    elapsed = time.perf_counter() - started
    summary = {
        "elapsed_seconds": round(elapsed, 3),
        "kpi_score_rows": len(kpi_scores),
        "subject_rows": len(subjects),
        "platform_rows": len(platforms),
        "critical_rows": len(conditions),
        "opportunity_rows": len(opportunities),
        "manifest": manifest,
        "output_dir": str(destination.name),
    }
    (destination / "scoring-summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def _merge_existing(destination: Path, tables: dict) -> dict:
    merged = {}
    keys = {
        "FactAssessmentKPIScore": ("assessment_date", "assessment_version", "kpi_id", "scoring_configuration_version"),
        "FactAssessmentSubject": ("assessment_date", "assessment_version", "subject_id", "scoring_configuration_version"),
        "FactAssessmentPlatform": ("assessment_date", "assessment_version", "scoring_configuration_version"),
        "FactCriticalCondition": ("assessment_date", "assessment_version", "condition_id", "scoring_configuration_version"),
        "FactImprovementOpportunity": ("opportunity_id",),
    }
    for name, rows in tables.items():
        path = destination / f"{name}.parquet"
        existing = _rows(path) if path.is_file() else []
        index = {tuple(row.get(field) for field in keys[name]): row for row in existing}
        for row in rows:
            index[tuple(row.get(field) for field in keys[name])] = row
        merged[name] = list(index.values())
    return merged
