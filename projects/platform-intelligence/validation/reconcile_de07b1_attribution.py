"""Revalidate preserved DE-07B consumption attribution findings."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from platform_intelligence.gold_v2.io import read_parquet_rows

PROJECT = Path(__file__).resolve().parents[1]
SILVER = PROJECT / "runtime" / "de07a1-replay-silver" / "kinfield-evidence-4" / "silver-schema-0" / "current" / "tables"
GOLD = PROJECT / "runtime" / "de07b1-gold-v2" / "kinfield-evidence-4" / "gold-schema-0" / "current" / "tables"
UNRESOLVED = "17e41285dd5f323f2e47f4ad2e14c9af7d6480344a37295bc7a33839ded6533c"
MODEL = "a118e99c-cf4d-5817-a886-8209275d2426"
OUT = PROJECT / "runtime" / "de07b1-attribution-reconciliation.json"


def main() -> int:
    events = read_parquet_rows(SILVER / "activity_event.parquet")
    classifications = {row["activity_event_id"]: row for row in read_parquet_rows(SILVER / "activity_classification.parquet")}
    attribution = read_parquet_rows(SILVER / "activity_attribution.parquet")
    gold_attr = read_parquet_rows(GOLD / "fact_activity_attribution.parquet")
    december = [row for row in gold_attr if row["assessment_date"] == "2026-12-15"]
    kinds = Counter(row.get("attribution_kind") for row in attribution)
    qualifying = sum(1 for row in events if (classifications.get(row["activity_event_id"]) or {}).get("activity_category") == "consumption")
    payload = {
        "canonical_activity_events": len(events),
        "qualifying_consumption_events": qualifying,
        "silver_attribution_rows": len(attribution),
        "silver_attribution_kinds": dict(kinds),
        "gold_attribution_rows": len(gold_attr),
        "gold_december_event_level_model": sum(1 for row in december if row.get("attribution_kind") == "event_level_model"),
        "gold_december_indirect_model": sum(1 for row in december if row.get("attribution_kind") == "indirect_model"),
        "gold_december_direct_model": sum(1 for row in december if row.get("attribution_kind") == "direct_model"),
        "gold_december_competing_structural": sum(1 for row in december if row.get("attribution_kind") == "competing_structural_binding"),
        "unresolved_export_preserved": any(row.get("activity_event_id") == UNRESOLVED for row in attribution),
        "model_a118_consumption_rows": sum(1 for row in december if row.get("target_artifact_id") == MODEL and row.get("consumption_eligible")),
        "competing_counted_as_consumption": sum(1 for row in gold_attr if row.get("attribution_kind") == "competing_structural_binding" and row.get("consumption_eligible")),
    }
    payload["ok"] = (
        payload["canonical_activity_events"] == 19997
        and payload["qualifying_consumption_events"] == 19953
        and payload["silver_attribution_rows"] == 39967
        and payload["gold_attribution_rows"] == 204676
        and payload["unresolved_export_preserved"]
        and payload["competing_counted_as_consumption"] == 0
        and payload["model_a118_consumption_rows"] > 0
    )
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
