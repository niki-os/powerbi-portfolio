"""Independent DE-07A.1 supplementary attribute audit. Does not transform Silver."""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from platform_intelligence.bronze_reader_v2 import BronzeEvidenceReader

ROOT = Path(__file__).resolve().parents[1]
BRONZE = Path(r"C:\Users\Niki2\AppData\Local\Temp\de07a1-baseline-runtime")
SILVER = ROOT / "runtime" / "de07a1-replay-silver" / "kinfield-evidence-4" / "silver-schema-0" / "current" / "tables"
OUT = ROOT / "runtime" / "de07a1-audit"
CATALOG = json.loads((ROOT / "config" / "contracts" / "source-catalog-2.json").read_text(encoding="utf-8"))
COLUMNS = json.loads((ROOT / "config" / "contracts" / "silver" / "column-schemas.json").read_text(encoding="utf-8"))


def payload_records(payload) -> list[dict]:
    if payload is None:
        return []
    if isinstance(payload, list):
        return [row for row in payload if isinstance(row, dict)]
    if isinstance(payload, dict):
        for key in ("records", "value", "items", "data"):
            if isinstance(payload.get(key), list):
                return [row for row in payload[key] if isinstance(row, dict)]
        if isinstance(payload.get("document"), dict):
            return [payload["document"]]
        return [payload]
    return []


def flatten_keys(row: dict, prefix: str = "") -> list[tuple[str, object]]:
    found = []
    for key, value in row.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            found.extend(flatten_keys(value, path))
        elif isinstance(value, list) and value and isinstance(value[0], dict):
            found.append((path, "list_of_objects"))
            found.extend(flatten_keys(value[0], f"{path}[]"))
        else:
            found.append((path, value))
    return found


def native_type(value) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int) and not isinstance(value, bool):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    text = str(value)
    if len(text) >= 10 and text[4] == "-" and text[7] == "-":
        return "date_or_timestamp"
    return "string"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    sources = [item["id"] for item in CATALOG.get("sources") or CATALOG.get("interfaces") or [] if str(item.get("id", "")).startswith("supplementary.")]
    if not sources:
        sources = [item["id"] for item in CATALOG if isinstance(item, dict) and str(item.get("id", "")).startswith("supplementary.")]
    reader = BronzeEvidenceReader(BRONZE)
    observations = list(reader.enumerate())
    by_source: dict[str, list[dict]] = defaultdict(list)
    for observation in observations:
        source_id = observation.get("source_id")
        if source_id in sources or str(source_id).startswith("supplementary."):
            by_source[source_id].append(observation)
    audit = {"catalog_sources": sources, "bronze_observations": len(observations), "sources": {}}
    for source_id in sorted(set(sources) | set(by_source)):
        records = []
        completeness = Counter()
        payload_keys = Counter()
        for observation in by_source.get(source_id, []):
            completeness[(observation.get("outcome") or {}).get("completeness") or "unknown"] += 1
            payload_id = (observation.get("response") or {}).get("payload_id")
            status = (observation.get("outcome") or {}).get("completeness")
            payload = None
            if payload_id and status in {"complete", "partial"}:
                payload = json.loads(reader.get_payload(observation["observation_id"]).decode("utf-8"))
                if isinstance(payload, dict):
                    payload_keys.update(payload.keys())
            records.extend(payload_records(payload))
        fields: dict[str, dict] = {}
        for record in records:
            for path, value in flatten_keys(record):
                item = fields.setdefault(path, {"present": 0, "non_null": 0, "types": Counter(), "samples": []})
                item["present"] += 1
                if value not in {None, ""}:
                    item["non_null"] += 1
                    item["types"][native_type(value)] += 1
                    if len(item["samples"]) < 3 and value not in item["samples"]:
                        item["samples"].append(value if not isinstance(value, (dict, list)) else str(type(value)))
        audit["sources"][source_id] = {
            "observations": len(by_source.get(source_id, [])),
            "completeness": dict(completeness),
            "records": len(records),
            "payload_keys": dict(payload_keys),
            "fields": {
                name: {
                    "present": item["present"],
                    "non_null": item["non_null"],
                    "types": dict(item["types"]),
                    "samples": item["samples"],
                }
                for name, item in sorted(fields.items())
            },
            "sample_record": records[0] if records else None,
        }
    activity_ops = Counter()
    activity_dataset = Counter()
    activity_report = Counter()
    consumption_like = 0
    for observation in observations:
        if observation.get("source_id") != "powerbi.activity_events":
            continue
        status = (observation.get("outcome") or {}).get("completeness")
        payload_id = (observation.get("response") or {}).get("payload_id")
        if not payload_id or status not in {"complete", "partial"}:
            continue
        payload = json.loads(reader.get_payload(observation["observation_id"]).decode("utf-8"))
        for event in payload.get("activityEventEntities") or []:
            if not isinstance(event, dict):
                continue
            operation = event.get("Operation") or event.get("Activity") or ""
            activity_ops[operation] += 1
            if event.get("DatasetId"):
                activity_dataset[operation] += 1
            if event.get("ReportId"):
                activity_report[operation] += 1
    audit["activity"] = {
        "operations": dict(activity_ops),
        "dataset_id_by_operation": dict(activity_dataset),
        "report_id_by_operation": dict(activity_report),
        "event_rows_including_duplicates": sum(activity_ops.values()),
    }
    silver_columns = {name: [col["name"] for col in cols] for name, cols in COLUMNS["tables"].items()}
    audit["silver_columns"] = {
        name: silver_columns.get(name)
        for name in [
            "ownership_assignment",
            "content_lifecycle_observation",
            "freshness_requirement",
            "governance_exception",
            "approved_external_admin",
            "workload_requirement",
            "capacity_expenditure",
            "license_expenditure",
            "gateway_architecture_assignment",
            "adoption_target",
            "governance_policy",
            "activity_attribution",
            "incident_observation",
            "employment_status_observation",
        ]
    }
    (OUT / "supplementary-audit.json").write_text(json.dumps(audit, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"sources": len(audit["sources"]), "observations": len(observations), "activity_ops": dict(activity_ops)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
