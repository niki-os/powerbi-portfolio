"""Independent checks for generated Kinfield evidence. This script does not import the generator."""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import date, datetime
from pathlib import Path


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    project = Path(argv[1]).resolve() if argv and len(argv) > 1 else Path.cwd()
    if not (project / "fixtures" / "kinfield" / "coverage.json").is_file():
        print("Kinfield evidence is missing. Run: python -m generation.generate_evidence")
        return 2
    kinfield = project / "fixtures" / "kinfield"
    failures: list[str] = []

    def check(name: str, condition: bool, detail: str) -> None:
        if not condition:
            failures.append(f"{name}: {detail}")

    coverage = load(kinfield / "coverage.json")
    index = load(kinfield / "scenario-index.json")
    manifest = load(kinfield / "generation-manifest.json")
    entities = index["entities"]
    check("kpi-count", len(index["kpis"]) == 22, f"found {len(index['kpis'])}")
    check("critical-count", len(index["critical_conditions"]) == 4, "critical conditions missing")
    for relative, digest in manifest["checksums"].items():
        file_path = kinfield / relative
        actual = hashlib.sha256(file_path.read_bytes()).hexdigest()
        check(f"checksum {relative}", actual == digest, "file bytes do not match the generation manifest")
    check("activity-count", coverage["activity_events"] + coverage.get("recovered_activity_events", 0) == 20000, str(coverage["activity_events"]))
    check("workspaces", len(coverage["workspaces"]) == 24, str(len(coverage["workspaces"])))
    check("models", len(coverage["models"]) == 28, str(len(coverage["models"])))
    check("gap-absent", not (kinfield / "api" / "activity" / "2026-08-15.json").is_file(), "gap day was generated")
    check("recovery-present", (kinfield / "recovery" / "api" / "activity" / "2026-08-15.json").is_file(), "recovered August 15 activity is missing")
    check("generator-version", manifest.get("generator_version") == "kinfield-evidence-4", str(manifest.get("generator_version")))
    check("previous-generator-version", manifest.get("previous_generator_version") == "kinfield-evidence-3", str(manifest.get("previous_generator_version")))
    recovered_ids = []
    for page in load(kinfield / "recovery" / "api" / "activity" / "2026-08-15.json")["pages"]:
        for event in page["activityEventEntities"]:
            recovered_ids.append(event["Id"])
            check("recovered-event-time", event["CreationTime"][:10] == "2026-08-15", event["Id"])
    check("recovered-count", len(recovered_ids) == coverage.get("recovered_activity_events"), str(len(recovered_ids)))
    check("no-december-16", not (kinfield / "api" / "activity" / "2026-12-16.json").is_file(), "December 16 activity exists")
    activity_ids = []
    late = 0
    for path in sorted((kinfield / "api" / "activity").glob("*.json")):
        day = path.stem
        check(f"activity-range {day}", "2026-04-01" <= day <= "2026-12-15" and day != "2026-08-15", day)
        for page in load(path)["pages"]:
            for event in page["activityEventEntities"]:
                activity_ids.append(event["Id"])
                created = event["CreationTime"][:10]
                check("event-time", "2026-04-01" <= created <= "2026-12-15", event["Id"])
                if path.stem > created:
                    late += 1
    check("activity-events", len(activity_ids) == coverage["activity_events"], str(len(activity_ids)))
    check("late-arrival", late >= 1, "no late-arriving activity row")
    check("duplicate-activity", len(activity_ids) != len(set(activity_ids)), "canonical duplicate activity id missing")
    scan = load(kinfield / "api" / "scanner" / "2026-12-15.json")["result"]["workspaces"]
    report_ids = {report["id"] for workspace in scan for report in workspace["reports"]}
    model_ids = {dataset["id"] for workspace in scan for dataset in workspace["datasets"]}
    check("report-inventory", len(report_ids) == 46, str(len(report_ids)))
    check("model-inventory", len(model_ids) == 28, str(len(model_ids)))
    june = load(kinfield / "api" / "scanner" / "2026-06-30.json")["result"]["workspaces"]
    created = {}
    for workspace in june:
        for report in workspace["reports"]:
            created[report["id"]] = report["createdDateTime"][:10]
    for key, expected_age in (("report-age-91", 91), ("report-age-90", 90), ("report-age-89", 89)):
        created_on = date.fromisoformat(created[entities[key]])
        age = (date(2026, 6, 30) - created_on).days
        check(key, age == expected_age, f"age {age}")
    views = _views(kinfield)
    for key in ("report-age-91", "report-age-90", "report-age-89", "report-new-unused"):
        check(f"unused {key}", views.get(entities[key], 0) == 0, "has views")
    check("old-used", views.get(entities["report-old-used"], 0) > 0, "no views")
    check("new-used", views.get(entities["report-new-used"], 0) > 0, "no December view")
    check("late-use", views.get(entities["report-late-use"], 0) > 0, "never received usage")
    endorsements = _endorsements(kinfield, entities["report-endorse-later"])
    check("endorsement-before", endorsements["2026-06-30"] is None, str(endorsements["2026-06-30"]))
    check("endorsement-after", endorsements["2026-10-31"] == "Certified", str(endorsements["2026-10-31"]))
    check("certified", _endorsement_on(kinfield, "2026-06-30", entities["report-certified"]) == "Certified", "missing Certified")
    check("promoted", _endorsement_on(kinfield, "2026-08-31", entities["report-promoted"]) == "Promoted", "missing Promoted")
    check("unendorsed", _endorsement_on(kinfield, "2026-08-31", entities["report-plain"]) is None, "plain report has an endorsement")
    access_july = load(kinfield / "api" / "access" / "2026-07-31.json")[entities["ws-platform-prod"]]["value"]
    access_june = load(kinfield / "api" / "access" / "2026-06-30.json")[entities["ws-platform-prod"]]["value"]
    access_sep = load(kinfield / "api" / "access" / "2026-09-30.json")[entities["ws-platform-prod"]]["value"]
    check("guest-admin-july", _has_admin(access_july, entities["idris"]), "July guest admin missing")
    check("guest-admin-june", not _has_admin(access_june, entities["idris"]), "guest admin applied before July")
    check("guest-admin-resolved", not _has_admin(access_sep, entities["idris"]), "guest admin still present in September")
    check("access-gap", "2026-08-31" in {row["date"] for row in coverage["skipped_access"]}, "missing access skip")
    incidents = load(kinfield / "supplementary" / "incidents.json")["records"]
    check("incident-count", len(incidents) == 20, str(len(incidents)))
    severe = next(row for row in incidents if row["incident_id"] == "INC-004")
    check("sev1-open-nov", severe["opened_time"] <= "2026-11-30" and severe["resolved_time"] > "2026-11-30", severe["resolved_time"])
    check("sev1-resolved-dec", severe["resolved_time"] <= "2026-12-15", severe["resolved_time"])
    check("duplicate-incident", any(row.get("duplicate_of") == "INC-001" for row in incidents), "duplicate incident missing")
    check("nonqualifying-incident", any(row["severity"] >= 3 for row in incidents), "no low-severity incident")
    capacity = load(kinfield / "supplementary" / "capacity_performance.json")["records"]
    rejected = 0
    for row in capacity:
        total = row["normal_operations"] + row["delayed_operations"] + row["rejected_operations"]
        split = row["interactive_operations"] + row["background_operations"]
        check("capacity-reconcile", total == row["eligible_operations"] and split == row["eligible_operations"], row["hour_start"])
        check("capacity-minutes", row["observed_minutes"] <= row["provisioned_minutes"], row["hour_start"])
        check("capacity-date", row["hour_start"] <= "2026-12-15T23:59:59Z", row["hour_start"])
        if row["capacity_id"] == entities["cap-platform"] and row["hour_start"].startswith("2026-11"):
            rejected += row["rejected_operations"]
    check("rejected-november", rejected > 100, str(rejected))
    check("rejected-december", sum(row["rejected_operations"] for row in capacity if row["capacity_id"] == entities["cap-platform"] and row["hour_start"].startswith("2026-12")) == 0, "December rejects remain")
    check("utilization-boundary", any(row["utilization_pct"] == 20 for row in capacity) and any(row["utilization_pct"] == 80 for row in capacity), "boundary hours missing")
    check("telemetry-gap", any(row["telemetry_observed"] is False for row in capacity), "no unobserved row")
    gateways = load(kinfield / "supplementary" / "gateway_availability.json")["records"]
    outage = [row for row in gateways if row["gateway_id"] == entities["gw-east"] and row["state"] == "unavailable" and row["interval_start"].startswith("2026-08-20")]
    check("gateway-outage", len(outage) > 12, str(len(outage)))
    check("gateway-maintenance", any(row["state"] == "maintenance" for row in gateways), "maintenance missing")
    check("gateway-unknown", any(row["state"] == "unknown" for row in gateways), "unknown interval missing")
    seen = {}
    overlap = False
    for row in gateways:
        key = row["gateway_id"]
        pair = (row["interval_start"], row["interval_end"])
        overlap = overlap or pair in seen.get(key, set())
        seen.setdefault(key, set()).add(pair)
        check("gateway-order", row["interval_start"] < row["interval_end"], row["interval_start"])
    check("gateway-overlap", not overlap, "duplicate gateway interval")
    refreshes = load(kinfield / "api" / "refreshes.json")
    truncated = [row for row in refreshes[entities["model-truncated"]] if row["startTime"].startswith("2026-09")]
    check("truncated-refresh", len(truncated) > 60, str(len(truncated)))
    check("failed-long", any(row["status"] == "Failed" and row.get("endTime") for row in refreshes[entities["model-failed-long"]]), "failed long refresh missing")
    check("unknown-refresh", any(row["status"] == "Unknown" for row in refreshes[entities["model-unknown"]]), "unknown refresh missing")
    check("directquery-empty", entities["model-direct"] not in refreshes, "directquery model has import refreshes")
    ownership = load(kinfield / "supplementary" / "ownership_registry.json")["records"]
    owned = {row["item_id"] for row in ownership}
    check("canonical-ownership", entities["model-unbound"] in owned and entities["report-personal-incomplete"] in owned, "canonical ownership is incomplete")
    check("absent-ownership", any(row["owner_status"] == "absent" for row in ownership), "confirmed absent owner missing")
    check("reassignment", sum(1 for row in ownership if row["item_id"] == entities["report-old-used"]) >= 2, "ownership was not reassigned")
    lifecycle = load(kinfield / "supplementary" / "content_lifecycle.json")["records"]
    life_ids = {row["content_id"] for row in lifecycle}
    created_at = {row["content_id"]: row["created_at"][:10] for row in lifecycle}
    check("lifecycle-reports", report_ids <= life_ids, "a report is missing lifecycle evidence")
    check("lifecycle-models", model_ids <= life_ids, "a model is missing lifecycle evidence")
    early_activity = 0
    for path in sorted((kinfield / "api" / "activity").glob("*.json")):
        for page in load(path)["pages"]:
            for event in page["activityEventEntities"]:
                created = created_at.get(event.get("ReportId"))
                if created and event["CreationTime"][:10] < created:
                    early_activity += 1
                if event["Activity"] == "ViewReport" and created:
                    if created > coverage["snapshot_dates"][0]:
                        observable = next((snap for snap in coverage["snapshot_dates"] if snap >= created), created)
                        check("view-after-snapshot", event["CreationTime"][:10] >= observable, event["Id"])
    check("activity-after-creation", early_activity == 0, str(early_activity))
    early_refresh = 0
    for model_id, rows in refreshes.items():
        created = created_at.get(model_id)
        if not created:
            continue
        early_refresh += sum(1 for row in rows if row["startTime"][:10] < created)
    check("refresh-after-creation", early_refresh == 0, str(early_refresh))
    december_created = {}
    for workspace in scan:
        for report in workspace["reports"]:
            december_created[report["id"]] = report["createdDateTime"][:10]
        for dataset in workspace["datasets"]:
            december_created[dataset["id"]] = created_at[dataset["id"]]
    buckets = set()
    assessment = date(2026, 12, 15)
    for created in december_created.values():
        age = (assessment - date.fromisoformat(created)).days
        if age <= 30:
            buckets.add("le_30")
        elif age <= 60:
            buckets.add("d31_60")
        elif age <= 90:
            buckets.add("d61_90")
        elif age <= 180:
            buckets.add("d91_180")
        elif age <= 365:
            buckets.add("d181_365")
        else:
            buckets.add("gt_365")
    check("december-age-buckets", buckets == {"le_30", "d31_60", "d61_90", "d91_180", "d181_365", "gt_365"}, str(sorted(buckets)))
    permissions = load(kinfield / "supplementary" / "item_permissions.json")["records"]
    check("empty-permission", any(row.get("observation_kind") == "empty" for row in permissions), "empty permission observation missing")
    licenses = load(kinfield / "api" / "licenses.json")
    check("empty-license", any(payload.get("value") == [] for payload in licenses.values()), "empty license response missing")
    check("license-complete", coverage.get("license_skipped_user_ids") == [], "canonical license extract still skipped")
    exceptions = load(kinfield / "supplementary" / "governance_exceptions.json")["records"]
    check("future-exception", any(row.get("effective_from") == "2026-12-01" for row in exceptions), "future exception missing")
    check("expired-exception", any(row.get("effective_to") == "2026-06-30" for row in exceptions), "expired exception missing")
    check("revoked-exception", any(row.get("approval_status") == "revoked" for row in exceptions), "revoked exception missing")
    west_nov = [row for row in gateways if row["gateway_id"] == entities["gw-west"] and row["interval_start"].startswith("2026-11-0")]
    check("november-west-coverage", len(west_nov) >= 24 * 7, str(len(west_nov)))
    check("december-snapshot", (kinfield / "api" / "scanner" / "2026-12-02.json").is_file(), "December 2 snapshot missing")
    spend = load(kinfield / "supplementary" / "license_expenditure.json")["records"]
    check("spend-periods", spend[-1]["period_end"] == "2026-12-15" and all(row["period_end"] <= "2026-12-15" for row in spend), spend[-1]["period_end"])
    capacity_spend = load(kinfield / "supplementary" / "capacity_expenditure.json")["records"]
    check("commercial-december-spend", not any(row["capacity_id"] == entities["cap-commercial"] and row["period_start"] == "2026-12-01" for row in capacity_spend), "suspended capacity still has December spend")
    users = load(kinfield / "api" / "users" / "2026-07-31.json")["pages"]
    flat_users = [row for page in users for row in page["value"]]
    check("people", len(flat_users) == 18, str(len(flat_users)))
    jules = next(row for row in flat_users if row["id"] == entities["jules"])
    check("departed-user", jules["accountEnabled"] is False, "departed user still enabled")
    check("validation-fixtures", all((project / relative).is_file() for relative in index["validation_only"]), "validation fixture missing")
    for assessment in coverage["assessment_dates"]:
        check(f"snapshot {assessment}", (kinfield / "api" / "scanner" / f"{assessment}.json").is_file(), "assessment snapshot missing")
    if failures:
        print(f"{len(failures)} evidence checks failed")
        for failure in failures[:30]:
            print(failure)
        return 1
    print(f"Evidence checks passed ({coverage['activity_events']} activity events, {coverage['refresh_attempts']} refreshes, {len(coverage['snapshot_dates'])} snapshots).")
    return 0


def _views(kinfield: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    for path in (kinfield / "api" / "activity").glob("*.json"):
        for page in load(path)["pages"]:
            for event in page["activityEventEntities"]:
                if event["Activity"] == "ViewReport":
                    counts[event["ReportId"]] = counts.get(event["ReportId"], 0) + 1
    return counts


def _endorsements(kinfield: Path, report_id: str) -> dict[str, str | None]:
    found = {}
    for day in ("2026-06-30", "2026-10-31"):
        found[day] = _endorsement_on(kinfield, day, report_id)
    return found


def _endorsement_on(kinfield: Path, day: str, report_id: str):
    payload = load(kinfield / "api" / "scanner" / f"{day}.json")
    for workspace in payload["result"]["workspaces"]:
        for report in workspace["reports"]:
            if report["id"] == report_id:
                details = report.get("endorsementDetails")
                if not details:
                    return None
                return details.get("endorsement")
    return None


def _has_admin(rows: list[dict], principal_id: str) -> bool:
    return any(row["identifier"] == principal_id and row["groupUserAccessRight"] == "Admin" for row in rows)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
