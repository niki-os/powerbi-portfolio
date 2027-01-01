"""Reconcile corrected Silver attribution populations into Gold v2."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from platform_intelligence.gold_v2.io import read_parquet_rows

PROJECT = Path(__file__).resolve().parents[1]
SILVER = PROJECT / "runtime" / "de07a1-replay-silver" / "kinfield-evidence-4" / "silver-schema-0" / "current" / "tables"
GOLD = PROJECT / "runtime" / "de07b-gold-v2" / "kinfield-evidence-4" / "gold-schema-0" / "current" / "tables"
UNRESOLVED = "17e41285dd5f323f2e47f4ad2e14c9af7d6480344a37295bc7a33839ded6533c"
MODEL = "a118e99c-cf4d-5817-a886-8209275d2426"


def main() -> None:
    events = read_parquet_rows(SILVER / "activity_event.parquet")
    attribution = read_parquet_rows(SILVER / "activity_attribution.parquet")
    gold_attr = [row for row in read_parquet_rows(GOLD / "fact_activity_attribution.parquet") if row["assessment_date"] == "2026-12-15"]
    gold_inact = [row for row in read_parquet_rows(GOLD / "fact_content_inactivity.parquet") if row["assessment_date"] == "2026-12-15"]
    kinds = Counter(row.get("attribution_kind") for row in attribution)
    payload = {
        "canonical_activity_events": len(events),
        "silver_attribution_rows": len(attribution),
        "silver_attribution_kinds": dict(kinds),
        "gold_december_attribution_rows": len(gold_attr),
        "gold_december_consumption_eligible": sum(1 for row in gold_attr if row.get("consumption_eligible")),
        "gold_december_direct_report_eligible": sum(1 for row in gold_attr if row.get("attribution_kind") == "direct_report" and row.get("consumption_eligible")),
        "gold_december_direct_report_non_consumption": sum(1 for row in gold_attr if row.get("attribution_kind") == "direct_report" and not row.get("counts_as_consumption")),
        "gold_december_event_level_model": sum(1 for row in gold_attr if row.get("attribution_kind") == "event_level_model"),
        "gold_december_indirect_model": sum(1 for row in gold_attr if row.get("attribution_kind") == "indirect_model"),
        "gold_december_direct_model": sum(1 for row in gold_attr if row.get("attribution_kind") == "direct_model"),
        "gold_december_competing_structural": sum(1 for row in gold_attr if row.get("attribution_kind") == "competing_structural_binding"),
        "gold_december_unresolved": [
            {
                "activity_event_id": row.get("activity_event_id"),
                "operation_name": row.get("operation_name"),
                "target_artifact_id": row.get("target_artifact_id"),
                "resolution_status": row.get("resolution_status"),
                "consumption_eligible": row.get("consumption_eligible"),
            }
            for row in gold_attr
            if row.get("activity_event_id") == UNRESOLVED or row.get("attribution_kind") == "missing_historical_binding"
        ],
        "model_a118_december": [row for row in gold_inact if row.get("artifact_id") == MODEL],
        "model_a118_attribution": [
            {
                "event_at": row.get("event_at"),
                "operation_name": row.get("operation_name"),
                "attribution_kind": row.get("attribution_kind"),
                "consumption_eligible": row.get("consumption_eligible"),
            }
            for row in gold_attr
            if row.get("target_artifact_id") == MODEL
        ],
        "august_original_events": len({row.get("activity_event_id") for row in read_parquet_rows(GOLD / "fact_activity_attribution.parquet") if row["assessment_date"] == "2026-08-31" and row["assessment_version"] == "kinfield-assessment-1"}),
        "august_restated_events": len({row.get("activity_event_id") for row in read_parquet_rows(GOLD / "fact_activity_attribution.parquet") if row["assessment_version"] == "kinfield-assessment-1-restated"}),
    }
    destination = PROJECT / "runtime" / "de07b-attribution-reconciliation.json"
    destination.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({key: payload[key] for key in payload if key not in {"model_a118_attribution", "gold_december_unresolved", "model_a118_december"}}, indent=2))
    print(json.dumps(payload["gold_december_unresolved"], indent=2))
    print(json.dumps(payload["model_a118_december"], indent=2, default=str))


if __name__ == "__main__":
    main()
