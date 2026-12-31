"""Persist isolated kinfield-silver-structural-validation-1 definition fixtures."""

from __future__ import annotations

import json
import shutil
import sys
from copy import deepcopy
from pathlib import Path

from generate_silver_validation_1 import TENANT, FixtureWriter
from platform_intelligence.report_definition_fixtures import pbir_definition, pbir_legacy_definition
from platform_intelligence.semantic_model_definition_fixtures import tmdl_definition, tmsl_definition

BASELINE_ID = "kinfield-silver-structural-validation-1"
T1 = "2026-12-10T10:00:00Z"
T2 = "2026-12-12T10:00:00Z"
T3 = "2026-12-14T10:00:00Z"
T4 = "2026-12-16T10:00:00Z"
T_LATE_OBSERVED = "2026-12-11T10:00:00Z"

WS = "a1111111-1111-4111-8111-111111111111"
RPT = "b1111111-1111-4111-8111-111111111111"
RPT_LEGACY = "b2222222-2222-4222-8222-222222222222"
MDL = "c1111111-1111-4111-8111-111111111111"
MDL_TMSL = "c2222222-2222-4222-8222-222222222222"


def _changed_pbir() -> dict:
    payload = pbir_definition("Sales Performance", MDL, changed=True)
    for part in payload["definition"]["parts"]:
        if part["path"] == "definition/pages/salespage000000000001/page.json":
            import base64

            page = json.loads(base64.b64decode(part["payload"]))
            page["displayName"] = "Sales Overview"
            part["payload"] = base64.b64encode(json.dumps(page, separators=(",", ":"), sort_keys=True).encode("utf-8")).decode("ascii")
        if part["path"] == "definition/pages/detailpage00000000002/page.json":
            import base64

            page = json.loads(base64.b64decode(part["payload"]))
            page["displayName"] = "Detail Renamed"
            part["payload"] = base64.b64encode(json.dumps(page, separators=(",", ":"), sort_keys=True).encode("utf-8")).decode("ascii")
    payload["definition"]["parts"] = [
        part
        for part in payload["definition"]["parts"]
        if part["path"] != "definition/pages/salespage000000000001/visuals/slicerregion0000006/visual.json"
    ]
    return payload


def _changed_tmdl() -> dict:
    payload = tmdl_definition("Model 1", changed=True)
    import base64

    for part in payload["definition"]["parts"]:
        if part["path"] == "definition/tables/Sales.tmdl":
            text = base64.b64decode(part["payload"]).decode("utf-8")
            text = text.replace("measure Revenue = SUM(Sales[Amount]) + 0", "measure 'Net Revenue' = SUM(Sales[Amount]) + 0")
            text = text.replace(
                "\tcolumn ProductKey\n",
                "\tcolumn Channel\n\t\tdataType: string\n\t\tsummarizeBy: none\n\t\tsourceColumn: Channel\n\n\tcolumn ProductKey\n",
            )
            text = text.replace("mode: import\n\t\tsource =\n\t\t\tlet\n\t\t\t    Source = SalesSource\n", "mode: directQuery\n\t\tsource =\n\t\t\tlet\n\t\t\t    Source = SalesSource\n")
            part["payload"] = base64.b64encode(text.encode("utf-8")).decode("ascii")
        if part["path"] == "definition/relationships.tmdl":
            text = base64.b64decode(part["payload"]).decode("utf-8")
            text = text.replace("relationship sales-date\n\tfromColumn: Sales.OrderDate\n\ttoColumn: Calendar.Date\n\tfromCardinality: many\n\ttoCardinality: one\n\tcrossFilteringBehavior: oneDirection\n\tisActive", "relationship sales-date\n\tfromColumn: Sales.OrderDate\n\ttoColumn: Calendar.Date\n\tfromCardinality: many\n\ttoCardinality: one\n\tcrossFilteringBehavior: oneDirection\n\tisActive: false")
            part["payload"] = base64.b64encode(text.encode("utf-8")).decode("ascii")
    return payload


def persist_structural_suite(runtime: Path, *, through: str | None = None) -> None:
    if runtime.exists() and through is None:
        shutil.rmtree(runtime)
    runtime.mkdir(parents=True, exist_ok=True)
    writer = FixtureWriter(runtime)
    writer.payload(
        "fabric.admin_workspaces",
        {"workspaces": [{"id": WS, "displayName": "Structural Workspace", "type": "Workspace", "state": "Active"}], "continuationToken": None, "continuationUri": None},
        T1,
    )
    writer.payload("fabric.report_definition", pbir_definition("Sales Performance", MDL), T1, resource_id=RPT, workspace_id=WS)
    writer.payload("fabric.report_definition", pbir_legacy_definition(MDL), T1, resource_id=RPT_LEGACY, workspace_id=WS)
    writer.payload("fabric.semantic_model_definition", tmdl_definition("Model 1"), T1, resource_id=MDL, workspace_id=WS)
    writer.payload("fabric.semantic_model_definition", tmsl_definition("Model TMSL"), T1, resource_id=MDL_TMSL, workspace_id=WS)
    writer.payload(
        "powerbi.workspace_scanner",
        {
            "workspaces": [
                {
                    "id": WS,
                    "name": "Structural Workspace",
                    "datasets": [
                        {
                            "id": MDL,
                            "name": "Model 1 Scanner",
                            "tables": [
                                {
                                    "name": "Sales",
                                    "isHidden": False,
                                    "columns": [{"name": "Amount", "dataType": "double"}],
                                    "measures": [{"name": "Revenue", "expression": "SUM(Sales[Amount])"}],
                                },
                                {"name": "Finance", "columns": [{"name": "Amount", "dataType": "double"}], "measures": [{"name": "Revenue", "expression": "SUM(Finance[Amount])"}]},
                            ],
                            "relationships": [],
                            "roles": [],
                            "expressions": [],
                        }
                    ],
                    "reports": [{"id": RPT, "name": "Sales Performance Scanner"}],
                }
            ]
        },
        T1,
    )
    if through == T1:
        return
    writer.payload("fabric.report_definition", pbir_definition("Sales Performance", MDL), T2, resource_id=RPT, workspace_id=WS)
    writer.payload("fabric.semantic_model_definition", tmdl_definition("Model 1"), T2, resource_id=MDL, workspace_id=WS)
    if through == T2:
        return
    writer.payload("fabric.report_definition", _changed_pbir(), T3, resource_id=RPT, workspace_id=WS)
    writer.payload("fabric.semantic_model_definition", _changed_tmdl(), T3, resource_id=MDL, workspace_id=WS)
    if through == T3:
        return
    writer.payload("fabric.report_definition", {"status": "incomplete"}, T4, resource_id=RPT, workspace_id=WS, completeness="partial")
    writer.outcome("fabric.report_definition", T4, resource_id=RPT_LEGACY, completeness="unauthorized", status_code=401)
    writer.payload(
        "fabric.semantic_model_definition",
        tmdl_definition("Model 1"),
        T4,
        resource_id=MDL,
        workspace_id=WS,
        observed=T_LATE_OBSERVED,
    )
    writer.payload("fabric.semantic_model_definition", tmdl_definition("Broken", malformed=True, unsafe=True), T4, resource_id="c3333333-3333-4333-8333-333333333333", workspace_id=WS)
    writer.payload("fabric.report_definition", {"definition": {"format": "PBIR", "parts": [{"path": "definition/report.json", "payload": "%%%", "payloadType": "InlineBase64"}]}}, T4, resource_id="b3333333-3333-4333-8333-333333333333", workspace_id=WS)
    writer.payload("fabric.semantic_model_definition", {"definition": {"format": "BIM-UNKNOWN", "parts": [{"path": "model.bim", "payload": "e30=", "payloadType": "InlineBase64"}]}}, T4, resource_id="c4444444-4444-4444-8444-444444444444", workspace_id=WS)


def main() -> int:
    project = Path(__file__).resolve().parents[1]
    runtime = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else project / "runtime" / "de06c-structural-bronze"
    persist_structural_suite(runtime)
    print(json.dumps({"baseline": BASELINE_ID, "runtime": str(runtime), "tenant": TENANT}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
