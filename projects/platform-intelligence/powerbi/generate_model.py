"""Generate the Platform Intelligence PBIP semantic model from sample-data CSVs."""

from __future__ import annotations

import csv
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SAMPLE = PROJECT / "sample-data"
MODEL = PROJECT / "PlatformIntelligence.SemanticModel"
DEFINITION = MODEL / "definition"
TABLES = DEFINITION / "tables"
PLACEHOLDER = "C:/path/to/powerbi-portfolio/projects/platform-intelligence/sample-data/"

BOOLEAN = {
    "Is Restated",
    "Is Partial Month",
    "Is Latest Official",
    "Is Default Trend",
    "Is Default Assessment",
    "Official Eligible",
    "Partial Month Prorate",
    "Maximum Inclusive",
    "Critical Cap Limits Official Gain",
    "Account Enabled",
}
DATE = {"Date", "Assessment Date", "Observation Start", "Observation End"}
INTEGER = {
    "Year",
    "Quarter Number",
    "Month Number",
    "Year Month Sort",
    "Day",
    "Assessment Sort",
    "Subject Sort",
    "KPI Sort",
    "Point Order",
    "Applicable KPI Count",
    "Scored KPI Count",
    "Not Applicable KPI Count",
    "Insufficient KPI Count",
    "Unavailable KPI Count",
}
HIDDEN_KEYS = {
    "Assessment Key",
    "KPI Key",
    "Subject Key",
    "Workspace Key",
    "Content Key",
    "Model Key",
    "User Key",
    "Capacity Key",
    "Gateway Key",
    "Condition Key",
    "Opportunity Key",
    "Curve Id",
    "Configuration Id",
    "Assessment Sort",
    "Subject Sort",
    "KPI Sort",
    "Year Month Sort",
    "Quarter Number",
    "Below First Point Score",
    "No Creation Curve Id",
    "Special Case",
    "Scoring Configuration",
    "Entity Id",
}
LABELS = {
    "DimDate": "Date",
    "DimAssessment": "Display Label",
    "DimSubject": "Subject",
    "DimKPI": "KPI",
    "DimWorkspace": "Workspace",
    "DimContent": "Content",
    "DimSemanticModel": "Semantic Model",
    "DimUser": "User",
    "DimCapacity": "Capacity",
    "DimGateway": "Gateway",
    "DimCriticalCondition": "Condition",
}

DESCRIPTIONS = {
    "DimDate": "Calendar covering the demonstration evidence window. Marked as the date table.",
    "DimAssessment": "One row per assessment version. Eight versions, including original and restated August.",
    "DimSubject": "One row per administration subject.",
    "DimKPI": "One row per approved KPI, including scoring metadata used by the scenario engine.",
    "FactAssessmentKPI": "One row per assessment version and KPI. Stores official actuals.",
    "FactAssessmentKPIScore": "One row per assessment version and KPI. Stores official scores.",
    "FactAssessmentSubject": "One row per assessment version and subject.",
    "FactAssessmentPlatform": "One row per assessment version. Stores official platform results.",
    "FactCriticalCondition": "One row per assessment version and critical condition.",
    "FactImprovementOpportunity": "One row per stored independent improvement scenario.",
    "FactKPIContribution": "One row per assessment, KPI, and contributing entity.",
    "FactScoringCurvePoint": "One row per scoring curve point, including the December incident proration curve.",
    "Metrics": "Explicit measures for official assessment, diagnostics, and scenarios.",
}


def q(name: str) -> str:
    if any(ch in name for ch in " '"):
        return "'" + name.replace("'", "''") + "'"
    return name


def m_type(column: str) -> str:
    if column in BOOLEAN:
        return "type logical"
    if column in DATE:
        return "type date"
    if column in INTEGER:
        return "Int64.Type"
    if column in {
        "Actual Value",
        "Numerator",
        "Denominator",
        "Evidence Coverage",
        "KPI Score",
        "Scoring Input Value",
        "Effective KPI Weight",
        "Weighted Contribution",
        "Applicable Target",
        "Estimated Unused Cost",
        "Official Subject Score",
        "Weighted Evidence Coverage",
        "Possible Lower Bound",
        "Possible Upper Bound",
        "Effective Relative Weight",
        "Official Platform Score",
        "Uncapped Platform Score",
        "Applicable Critical Cap",
        "Score Reduction From Cap",
        "Observed Value",
        "Applicable Cap",
        "Current Actual",
        "Current KPI Score",
        "Target Actual",
        "Target Score",
        "Potential KPI Score Improvement",
        "Potential Subject Score Improvement",
        "Potential Uncapped Platform Improvement",
        "Potential Official Platform Improvement",
        "Input Value",
        "Score",
        "Relative Weight",
        "Minimum",
        "Maximum",
        "Cap",
        "Threshold",
        "Below First Point Score",
        "Full Month Target",
        "Minimum Consumption Target",
    }:
        return "type number"
    return "type text"


def data_type(column: str) -> str:
    kind = m_type(column)
    return {
        "type logical": "boolean",
        "type date": "dateTime",
        "Int64.Type": "int64",
        "type number": "double",
        "type text": "string",
    }[kind]


def columns_of(name: str) -> list[str]:
    with (SAMPLE / f"{name}.csv").open(encoding="utf-8", newline="") as handle:
        return next(csv.reader(handle))


def write_import_table(name: str) -> None:
    columns = columns_of(name)
    lines = [f"/// {DESCRIPTIONS.get(name, name)}", f"table {q(name)}"]
    if name == "DimDate":
        lines.append("\tdataCategory: Time")
    lines.append("")
    for column in columns:
        lines.append(f"\tcolumn {q(column)}")
        lines.append(f"\t\tdataType: {data_type(column)}")
        if column in HIDDEN_KEYS or column.endswith(" Key"):
            lines.append("\t\tisHidden")
        primary = {
            "DimDate": "Date",
            "DimAssessment": "Assessment Key",
            "DimSubject": "Subject Key",
            "DimKPI": "KPI Key",
            "DimWorkspace": "Workspace Key",
            "DimContent": "Content Key",
            "DimSemanticModel": "Model Key",
            "DimUser": "User Key",
            "DimCapacity": "Capacity Key",
            "DimGateway": "Gateway Key",
            "DimCriticalCondition": "Condition Key",
            "DimScoringCurve": "Curve Id",
            "DimKPIWeight": "KPI Key",
            "DimSubjectWeight": "Subject Key",
        }
        if primary.get(name) == column:
            lines.append("\t\tisUnique")
        if name == "DimDate" and column == "Date":
            lines.append("\t\tisKey")
        if LABELS.get(name) == column:
            lines.append("\t\tisDefaultLabel")
        if column == "Month Name":
            lines.append("\t\tsortByColumn: 'Month Number'")
        if column == "Year Month":
            lines.append("\t\tsortByColumn: 'Year Month Sort'")
        if column == "Display Label":
            lines.append("\t\tsortByColumn: 'Assessment Sort'")
        if name == "DimSubject" and column == "Subject":
            lines.append("\t\tsortByColumn: 'Subject Sort'")
        if name == "DimKPI" and column == "KPI":
            lines.append("\t\tsortByColumn: 'KPI Sort'")
        lines.append("\t\tsummarizeBy: none")
        lines.append(f"\t\tsourceColumn: {column}")
        if column in DATE:
            lines.append("\t\tformatString: yyyy-mm-dd")
            lines.append("")
            lines.append("\t\tannotation UnderlyingDateTimeDataType = Date")
        lines.append("")
    typed = ", ".join(f'{{"{column}", {m_type(column)}}}' for column in columns)
    lines.extend(
        [
            f"\tpartition {q(name)} = m",
            "\t\tmode: import",
            "\t\tsource =",
            "\t\t\t\tlet",
            f'\t\t\t\t    Source = Csv.Document(File.Contents(DataFolder & "{name}.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
            "\t\t\t\t    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
            f'\t\t\t\t    Typed = Table.TransformColumnTypes(Promoted, {{{typed}}}, "en-US")',
            "\t\t\t\tin",
            "\t\t\t\t    Typed",
            "",
        ]
    )
    (TABLES / f"{name}.tmdl").write_text("\n".join(lines), encoding="utf-8")


def write_calculated(name: str, description: str, expression: str, columns: list[tuple[str, str, str]]) -> None:
    lines = [f"/// {description}", f"table {q(name)}", ""]
    for column, dtype, source in columns:
        lines.append(f"\tcolumn {q(column)}")
        lines.append(f"\t\tdataType: {dtype}")
        lines.append("\t\tsummarizeBy: none")
        lines.append(f"\t\tsourceColumn: {source}")
        if column.endswith(" Key") or column in {"Policy Sort"}:
            lines.append("\t\tisHidden")
        lines.append("")
    lines.extend(
        [
            f"\tpartition {q(name)} = calculated",
            "\t\tmode: import",
            f"\t\tsource = {expression}",
            "",
        ]
    )
    (TABLES / f"{name}.tmdl").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    (DEFINITION / "cultures").mkdir(parents=True, exist_ok=True)
    imported = [
        "DimDate",
        "DimAssessment",
        "DimSubject",
        "DimKPI",
        "DimWorkspace",
        "DimContent",
        "DimSemanticModel",
        "DimUser",
        "DimCapacity",
        "DimGateway",
        "DimCriticalCondition",
        "DimScoringCurve",
        "DimGradeBoundary",
        "DimSubjectWeight",
        "DimKPIWeight",
        "FactScoringCurvePoint",
        "FactAssessmentKPI",
        "FactAssessmentKPIScore",
        "FactAssessmentSubject",
        "FactAssessmentPlatform",
        "FactCriticalCondition",
        "FactImprovementOpportunity",
        "FactKPIContribution",
    ]
    for name in imported:
        write_import_table(name)

    weights = [
        ("Scenario Inventory Weight", "inventory"),
        ("Scenario Governance Weight", "governance"),
        ("Scenario Semantic Weight", "semantic"),
        ("Scenario Reliability Weight", "reliability"),
        ("Scenario Usage Weight", "usage"),
        ("Scenario FinOps Weight", "finops"),
        ("Scenario KPI Weight 1", "kpi1"),
        ("Scenario KPI Weight 2", "kpi2"),
        ("Scenario KPI Weight 3", "kpi3"),
        ("Scenario KPI Weight 4", "kpi4"),
    ]
    for name, _ in weights:
        write_calculated(
            name,
            "Disconnected what-if weight. Default selection is 1. Zero excludes the member from an alternative scenario.",
            "GENERATESERIES ( 0, 3, 0.25 )",
            [("Value", "double", "[Value]")],
        )
    write_calculated(
        "Scenario Ratio Input",
        "Disconnected hypothetical ratio actual. Leave unselected to keep the official actual.",
        "SELECTCOLUMNS ( GENERATESERIES ( 0, 100, 1 ), \"Value\", [Value] / 100 )",
        [("Value", "double", "[Value]")],
    )
    write_calculated(
        "Scenario Quantity Input",
        "Disconnected hypothetical count, ratio, or demonstration-dollar actual. Leave unselected to keep the official actual.",
        "GENERATESERIES ( 0, 400, 1 )",
        [("Value", "double", "[Value]")],
    )
    write_calculated(
        "Scenario Policy",
        "Disconnected scoring-policy scenario. Official keeps the imported curve. Stricter and More lenient apply a documented constrained adjustment.",
        'DATATABLE ( "Policy", STRING, "Policy Sort", INTEGER, { { "Official", 1 }, { "Stricter", 2 }, { "More lenient", 3 } } )',
        [("Policy", "string", "[Policy]"), ("Policy Sort", "int64", "[Policy Sort]")],
    )
    write_calculated(
        "Scenario Remediation",
        "Disconnected critical-condition remediation choices. Selecting a condition assumes it is resolved in the scenario only.",
        'DATATABLE ( "Condition Key", STRING, { { "unauthorized_guest_administrator" }, { "significant_production_gateway_outage" }, { "open_severity_1_incident" }, { "excessive_rejected_capacity_operations" } } )',
        [("Condition Key", "string", "[Condition Key]")],
    )
    write_calculated(
        "Scenario Subject",
        "Disconnected subject selector for KPI weight simulation. KPI weights are adjusted for one subject at a time.",
        'DATATABLE ( "Subject Key", STRING, "Subject", STRING, "Subject Sort", INTEGER, { { "inventory_content_hygiene", "Inventory & Content Hygiene", 1 }, { "governance_security", "Governance & Security", 2 }, { "semantic_model_data_health", "Semantic Model & Data Health", 3 }, { "reliability_operations", "Reliability & Operations", 4 }, { "usage_adoption", "Usage & Adoption Effectiveness", 5 }, { "finops_capacity", "FinOps & Capacity Management", 6 } } )',
        [("Subject Key", "string", "[Subject Key]"), ("Subject", "string", "[Subject]"), ("Subject Sort", "int64", "[Subject Sort]")],
    )

    relationships = """
relationship AssessmentDate
	fromColumn: DimAssessment.'Assessment Date'
	toColumn: DimDate.Date

relationship KPIActualAssessment
	fromColumn: FactAssessmentKPI.'Assessment Key'
	toColumn: DimAssessment.'Assessment Key'

relationship KPIActualKPI
	fromColumn: FactAssessmentKPI.'KPI Key'
	toColumn: DimKPI.'KPI Key'

relationship KPIScoreAssessment
	fromColumn: FactAssessmentKPIScore.'Assessment Key'
	toColumn: DimAssessment.'Assessment Key'

relationship KPIScoreKPI
	fromColumn: FactAssessmentKPIScore.'KPI Key'
	toColumn: DimKPI.'KPI Key'

relationship SubjectAssessment
	fromColumn: FactAssessmentSubject.'Assessment Key'
	toColumn: DimAssessment.'Assessment Key'

relationship SubjectSubject
	fromColumn: FactAssessmentSubject.'Subject Key'
	toColumn: DimSubject.'Subject Key'

relationship PlatformAssessment
	fromColumn: FactAssessmentPlatform.'Assessment Key'
	toColumn: DimAssessment.'Assessment Key'

relationship CriticalAssessment
	fromColumn: FactCriticalCondition.'Assessment Key'
	toColumn: DimAssessment.'Assessment Key'

relationship CriticalCondition
	fromColumn: FactCriticalCondition.'Condition Key'
	toColumn: DimCriticalCondition.'Condition Key'

relationship OpportunityAssessment
	fromColumn: FactImprovementOpportunity.'Assessment Key'
	toColumn: DimAssessment.'Assessment Key'

relationship OpportunityKPI
	fromColumn: FactImprovementOpportunity.'KPI Key'
	toColumn: DimKPI.'KPI Key'

relationship OpportunityCondition
	fromColumn: FactImprovementOpportunity.'Condition Key'
	toColumn: DimCriticalCondition.'Condition Key'

relationship ContributionAssessment
	fromColumn: FactKPIContribution.'Assessment Key'
	toColumn: DimAssessment.'Assessment Key'

relationship ContributionKPI
	fromColumn: FactKPIContribution.'KPI Key'
	toColumn: DimKPI.'KPI Key'

relationship KPISubject
	fromColumn: DimKPI.'Subject Key'
	toColumn: DimSubject.'Subject Key'

relationship CurvePoint
	fromColumn: FactScoringCurvePoint.'Curve Id'
	toColumn: DimScoringCurve.'Curve Id'
""".strip() + "\n"
    (DEFINITION / "relationships.tmdl").write_text(relationships, encoding="utf-8")

    calculated = [name for name, _ in weights] + [
        "Scenario Ratio Input",
        "Scenario Quantity Input",
        "Scenario Policy",
        "Scenario Remediation",
        "Scenario Subject",
        "Metrics",
    ]
    all_tables = imported + calculated
    model = [
        "/// Kinfield platform intelligence demonstration model. Official scores are stored results. Scenario measures never replace them.",
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tdiscourageImplicitMeasures",
        "\tsourceQueryCulture: en-US",
        "",
        "annotation __PBI_TimeIntelligenceEnabled = 0",
        "",
        "annotation PBI_QueryOrder = " + json.dumps(all_tables + ["DataFolder"]),
        "",
        "annotation PBI_ProTooling = [\"DevMode\"]",
        "",
    ]
    model.extend(f"ref table {q(name)}" for name in all_tables)
    model.extend(["", "ref cultureInfo en-US", ""])
    (DEFINITION / "model.tmdl").write_text("\n".join(model), encoding="utf-8")
    (DEFINITION / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1606\n", encoding="utf-8")
    (DEFINITION / "cultures" / "en-US.tmdl").write_text("cultureInfo en-US\n", encoding="utf-8")
    (DEFINITION / "expressions.tmdl").write_text(
        "/// Folder that contains the Platform Intelligence CSV exports. Include a trailing slash. The committed value is a public placeholder.\n"
        f'expression DataFolder = "{PLACEHOLDER}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n',
        encoding="utf-8",
    )
    MODEL.mkdir(parents=True, exist_ok=True)
    (MODEL / "definition.pbism").write_text(
        json.dumps(
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
                "version": "4.2",
                "settings": {},
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(imported)} import tables")


if __name__ == "__main__":
    main()
