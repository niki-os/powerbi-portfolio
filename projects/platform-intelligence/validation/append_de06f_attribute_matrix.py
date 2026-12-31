"""Append independently validated activity and refresh metadata attributes."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from platform_intelligence.bronze_reader_v2 import BronzeEvidenceReader
import pyarrow.parquet as pq

from platform_intelligence.silver_v2.storage import table_to_rows

ROOT = Path(__file__).resolve().parents[1]
MATRIX = ROOT / "docs" / "engineering" / "silver-v2-attribute-validation-matrix.csv"
BRONZE = ROOT / "runtime" / "de05-samples"
SILVER = ROOT / "runtime" / "de06f-metadata-silver" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current"


def main() -> None:
    reader = BronzeEvidenceReader(BRONZE)
    activity = None
    refresh = None
    for observation in reader.enumerate():
        payload_id = (observation.get("response") or {}).get("payload_id")
        completeness = (observation.get("outcome") or {}).get("completeness")
        if not payload_id or completeness not in {"complete", "partial"}:
            continue
        payload = json.loads(reader.get_payload(observation["observation_id"]).decode("utf-8"))
        if observation.get("source_id") == "powerbi.activity_events" and activity is None:
            event = (payload.get("activityEventEntities") or [None])[0]
            if event:
                activity = (observation["observation_id"], event)
        if observation.get("source_id") == "powerbi.refresh_history" and refresh is None:
            row = (payload.get("value") or [None])[0]
            if row:
                refresh = (observation["observation_id"], row)
    events = {row["source_event_id"]: row for row in table_to_rows(pq.read_table(SILVER / "tables" / "activity_event.parquet"))}
    refreshes = {row["request_id"]: row for row in table_to_rows(pq.read_table(SILVER / "tables" / "refresh_event.parquet"))}
    new_rows = []
    if activity:
        observation_id, event = activity
        actual = events[event["Id"]]["operation_name"]
        new_rows.append({
            "metadata_attribute_identifier": "usage.activity.operation",
            "silver_table": "activity_event",
            "silver_column": "operation_name",
            "source_contract": "powerbi.activity_events",
            "source_payload_path": "activityEventEntities[].Operation",
            "transformation_rule": "preserve native operation",
            "expected_value": event.get("Operation") or event.get("Activity"),
            "actual_value": actual,
            "evidence_reference": observation_id,
            "validation_method": "independent Bronze payload inspection",
            "validation_outcome": "independently_validated" if actual == (event.get("Operation") or event.get("Activity")) else "failed",
            "relevant_limitations": "",
            "evidence_baseline": "kinfield-metadata-acquisition-1",
        })
    if refresh:
        observation_id, row = refresh
        actual = refreshes[row["requestId"]]["refresh_status"]
        new_rows.append({
            "metadata_attribute_identifier": "usage.refresh.history",
            "silver_table": "refresh_event",
            "silver_column": "refresh_status",
            "source_contract": "powerbi.refresh_history",
            "source_payload_path": "value[].status",
            "transformation_rule": "preserve native refresh status",
            "expected_value": row.get("status"),
            "actual_value": actual,
            "evidence_reference": observation_id,
            "validation_method": "independent Bronze payload inspection",
            "validation_outcome": "independently_validated" if actual == row.get("status") else "failed",
            "relevant_limitations": "",
            "evidence_baseline": "kinfield-metadata-acquisition-1",
        })
    existing = list(csv.DictReader(MATRIX.open(encoding="utf-8")))
    fieldnames = list(existing[0])
    present = {row["metadata_attribute_identifier"] for row in existing}
    with MATRIX.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        for row in new_rows:
            if row["metadata_attribute_identifier"] not in present:
                writer.writerow(row)
    print(json.dumps({"added": [row["metadata_attribute_identifier"] for row in new_rows if row["metadata_attribute_identifier"] not in present], "outcomes": [row["validation_outcome"] for row in new_rows]}))


if __name__ == "__main__":
    main()
