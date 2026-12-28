"""Generate Inventory Hygiene TMDL tables from the exported CSV contracts."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "PlatformIntelligence.SemanticModel" / "definition" / "tables"


def _quote(name: str) -> str:
    return f"'{name}'" if any(ch in name for ch in " -≤–>%") or name[0].isdigit() else name


def _column(name: str, spec: dict) -> str:
    lines = [f"\tcolumn {_quote(name)}"]
    if spec.get("description"):
        lines.insert(0, f"\t/// {spec['description']}")
    lines.append(f"\t\tdataType: {spec['type']}")
    if spec.get("hidden"):
        lines.append("\t\tisHidden")
    if spec.get("unique"):
        lines.append("\t\tisUnique")
    if spec.get("format"):
        lines.append(f"\t\tformatString: {spec['format']}")
    if spec.get("label"):
        lines.append("\t\tisDefaultLabel")
    lines.append("\t\tsummarizeBy: none")
    lines.append(f"\t\tsourceColumn: {name}")
    if spec.get("sort"):
        lines.append(f"\t\tsortByColumn: {_quote(spec['sort'])}")
    if spec["type"] == "dateTime" and spec.get("date_only"):
        lines.append("")
        lines.append("\t\tannotation UnderlyingDateTimeDataType = Date")
    return "\n".join(lines)


def _partition(table: str, columns: list[tuple[str, dict]]) -> str:
    typed = ", ".join(f'{{"{name}", {spec["m"]}}}' for name, spec in columns)
    return "\n".join(
        [
            f"\tpartition {table} = m",
            "\t\tmode: import",
            "\t\tsource =",
            "\t\t\t\tlet",
            f'\t\t\t\t    Source = Csv.Document(File.Contents(DataFolder & "{table}.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
            "\t\t\t\t    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
            f'\t\t\t\t    Typed = Table.TransformColumnTypes(Promoted, {{{typed}}}, "en-US")',
            "\t\t\t\tin",
            "\t\t\t\t    Typed",
        ]
    )


def write_table(name: str, description: str, columns: list[tuple[str, dict]]) -> None:
    body = [f"/// {description}", f"table {name}", ""]
    body.extend(_column(col, spec) + "\n" for col, spec in columns)
    body.append(_partition(name, columns))
    body.append("")
    (TABLES / f"{name}.tmdl").write_text("\n".join(body), encoding="utf-8")


TEXT = {"type": "string", "m": "type text"}
HIDDEN = {"type": "string", "m": "type text", "hidden": True}
INT = {"type": "int64", "m": "Int64.Type"}
HIDDEN_INT = {"type": "int64", "m": "Int64.Type", "hidden": True}
NUM = {"type": "double", "m": "type number"}
BOOL = {"type": "boolean", "m": "type logical"}
DATE = {"type": "dateTime", "m": "type date", "format": "yyyy-mm-dd", "date_only": True}
DATETIME = {"type": "dateTime", "m": "type datetime", "format": "yyyy-mm-dd hh:nn:ss"}


TABLE_SPECS = {
    "DimAgeBucket": (
        "Mutually exclusive item-age buckets. Unknown is reserved for missing, invalid, or negative ages.",
        [
            ("Age Bucket Key", {**HIDDEN, "unique": True}),
            ("Age Bucket", {**TEXT, "label": True, "sort": "Age Bucket Sort"}),
            ("Age Bucket Sort", HIDDEN_INT),
            ("Minimum Days", HIDDEN_INT),
            ("Maximum Days", HIDDEN_INT),
        ],
    ),
    "DimUsageClassification": (
        "Unused-content diagnostic classifications. These are not a used/unused Boolean.",
        [
            ("Usage Classification Key", {**HIDDEN, "unique": True}),
            ("Usage Classification", {**TEXT, "label": True, "sort": "Usage Classification Sort"}),
            ("Usage Classification Sort", HIDDEN_INT),
        ],
    ),
    "DimOwnershipClassification": (
        "Item-level ownership classifications for orphaned-content diagnostics.",
        [
            ("Ownership Classification Key", {**HIDDEN, "unique": True}),
            ("Ownership Classification", {**TEXT, "label": True, "sort": "Ownership Classification Sort"}),
            ("Ownership Classification Sort", HIDDEN_INT),
        ],
    ),
    "DimFreshnessClassification": (
        "Semantic-model freshness classifications used by stale-content diagnostics.",
        [
            ("Freshness Classification Key", {**HIDDEN, "unique": True}),
            ("Freshness Classification", {**TEXT, "label": True, "sort": "Freshness Classification Sort"}),
            ("Freshness Classification Sort", HIDDEN_INT),
        ],
    ),
    "DimItemType": (
        "Content item types. Official Inventory Hygiene KPIs currently include reports and semantic models only.",
        [
            ("Item Type Key", {**HIDDEN, "unique": True}),
            ("Item Type", {**TEXT, "label": True, "sort": "Item Type Sort"}),
            ("Item Type Sort", HIDDEN_INT),
            ("Unused KPI Eligible Type", BOOL),
            ("Orphan KPI Eligible Type", BOOL),
        ],
    ),
    "DimAssessmentWorkspace": (
        "One row per assessment version and workspace. This is the item and report workspace role.",
        [
            ("Assessment Workspace Key", {**HIDDEN, "unique": True}),
            ("Assessment Key", HIDDEN),
            ("Workspace Key", HIDDEN),
            ("Workspace", {**TEXT, "label": True}),
            ("Workspace Type", TEXT),
            ("Workspace State", TEXT),
        ],
    ),
    "DimModelWorkspace": (
        "Role-playing copy of the assessment-relative workspace snapshot for semantic-model workspace filtering.",
        [
            ("Assessment Workspace Key", {**HIDDEN, "unique": True}),
            ("Assessment Key", HIDDEN),
            ("Workspace Key", HIDDEN),
            ("Workspace", {**TEXT, "label": True}),
            ("Workspace Type", TEXT),
            ("Workspace State", TEXT),
        ],
    ),
    "FactInventoryItem": (
        "One row per assessment version and content item. Historical names and workspace placement are stored on the fact.",
        [
            ("Assessment Key", HIDDEN),
            ("Assessment Item Key", {**HIDDEN, "unique": True}),
            ("Evidence Cutoff", HIDDEN),
            ("Item Key", HIDDEN),
            ("Item Name", {**TEXT, "label": True}),
            ("Item Type Key", HIDDEN),
            ("Item Type", TEXT),
            ("Workspace Key", HIDDEN),
            ("Workspace Name", TEXT),
            ("Workspace Type", TEXT),
            ("Workspace State", TEXT),
            ("Assessment Workspace Key", HIDDEN),
            ("Created At", DATETIME),
            ("Deleted At", DATETIME),
            ("Lifecycle Status", TEXT),
            ("Item Age Days", INT),
            ("Age Bucket Key", HIDDEN),
            ("Age Bucket", TEXT),
            ("Age Bucket Sort", HIDDEN_INT),
            ("Unused KPI In Scope", BOOL),
            ("Unused KPI Eligible", BOOL),
            ("Usage Classification Key", HIDDEN),
            ("Usage Classification", TEXT),
            ("Usage Reason", TEXT),
            ("Qualifying Usage In Window", BOOL),
            ("Activity Window Complete", BOOL),
            ("Last Qualifying Usage At", DATETIME),
            ("Days Since Last Qualifying Usage", INT),
            ("Never Used Claim Supported", BOOL),
            ("Ownership Classification Key", HIDDEN),
            ("Ownership Classification", TEXT),
            ("Ownership Evidence Status", TEXT),
            ("Orphan Classification", TEXT),
            ("Orphan Reason", TEXT),
            ("Valid Owner Count", INT),
            ("Active Employee Owner Count", INT),
            ("Approved Non Person Owner Count", INT),
            ("Invalid Owner Count", INT),
            ("No Active Employee Owner", BOOL),
            ("Official Orphan", BOOL),
            ("Ownership Assessed", BOOL),
            ("Evidence Completeness", TEXT),
            ("Snapshot Date", DATE),
        ],
    ),
    "FactItemOwner": (
        "One row per assessment version, item, and current ownership observation. Missing ownership is an explicit row.",
        [
            ("Assessment Key", HIDDEN),
            ("Item Key", HIDDEN),
            ("Item Type Key", HIDDEN),
            ("Assessment Workspace Key", HIDDEN),
            ("Owner Principal Key", HIDDEN),
            ("Owner Kind", TEXT),
            ("Owner Status", TEXT),
            ("Owner Validity", TEXT),
            ("Effective From", DATE),
            ("Effective To", DATE),
            ("Is Valid Owner", BOOL),
            ("Is Active Employee Owner", BOOL),
            ("Is Approved Non Person Owner", BOOL),
        ],
    ),
    "FactModelFreshness": (
        "One row per assessment version and semantic model. This is the stale-content KPI grain.",
        [
            ("Assessment Key", HIDDEN),
            ("Evidence Cutoff", HIDDEN),
            ("Model Key", HIDDEN),
            ("Semantic Model", {**TEXT, "label": True}),
            ("Workspace Key", HIDDEN),
            ("Workspace Name", TEXT),
            ("Assessment Workspace Key", HIDDEN),
            ("Associated Report Count", INT),
            ("Refresh Dependent", BOOL),
            ("Freshness Class", TEXT),
            ("Max Age Hours", NUM),
            ("Last Successful Refresh At", DATETIME),
            ("Hours Since Last Successful Refresh", {**NUM, "format": "0.00"}),
            ("Days Since Last Successful Refresh", {**NUM, "format": "0.00"}),
            ("Freshness Classification Key", HIDDEN),
            ("Freshness Classification", TEXT),
            ("Stale Status", BOOL),
            ("Refresh Evidence Status", TEXT),
            ("Refresh KPI Eligible", BOOL),
            ("Last Refresh Status", TEXT),
        ],
    ),
    "FactReportModelBinding": (
        "One row per assessment version and report, plus one row for each semantic model with no associated report.",
        [
            ("Assessment Key", HIDDEN),
            ("Evidence Cutoff", HIDDEN),
            ("Binding Row Key", {**HIDDEN, "unique": True}),
            ("Report Key", HIDDEN),
            ("Report Name", {**TEXT, "label": True}),
            ("Report Workspace Key", HIDDEN),
            ("Workspace Name", TEXT),
            ("Report Assessment Workspace Key", HIDDEN),
            ("Model Key", HIDDEN),
            ("Semantic Model", TEXT),
            ("Model Workspace Key", HIDDEN),
            ("Model Workspace Name", TEXT),
            ("Model Assessment Workspace Key", HIDDEN),
            ("Has Associated Report", BOOL),
            ("Binding Evidence Status", TEXT),
            ("Last Successful Refresh At", DATETIME),
            ("Last Successful Refresh Date", DATE),
            ("Hours Since Last Successful Refresh", {**NUM, "format": "0.00"}),
            ("Days Since Last Successful Refresh", {**NUM, "format": "0.00"}),
            ("Max Age Hours", NUM),
            ("Freshness Class", TEXT),
            ("Freshness Classification Key", HIDDEN),
            ("Freshness Classification", TEXT),
            ("Stale Status", BOOL),
            ("Refresh Evidence Status", TEXT),
        ],
    ),
}


def main() -> None:
    for name, (description, columns) in TABLE_SPECS.items():
        write_table(name, description, columns)
    print(f"Wrote {len(TABLE_SPECS)} TMDL tables")


if __name__ == "__main__":
    main()
