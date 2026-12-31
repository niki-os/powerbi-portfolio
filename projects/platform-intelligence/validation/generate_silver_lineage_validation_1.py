"""Persist isolated kinfield-silver-lineage-validation-1 Bronze fixtures."""

from __future__ import annotations

import base64
import json
import shutil
import sys
from pathlib import Path

from generate_silver_validation_1 import TENANT, FixtureWriter
from platform_intelligence.report_definition_fixtures import pbir_definition
from platform_intelligence.semantic_model_definition_fixtures import tmdl_definition

BASELINE_ID = "kinfield-silver-lineage-validation-1"
T1 = "2026-12-10T10:00:00Z"
T2 = "2026-12-12T10:00:00Z"
T3 = "2026-12-14T10:00:00Z"
T4 = "2026-12-16T10:00:00Z"
T_LATE_OBSERVED = "2026-12-11T10:00:00Z"

WS_A = "a1111111-1111-4111-8111-111111111111"
WS_B = "a2222222-2222-4222-8222-222222222222"
RPT_SAME = "b1111111-1111-4111-8111-111111111111"
RPT_CROSS = "b2222222-2222-4222-8222-222222222222"
RPT_MISSING = "b3333333-3333-4333-8333-333333333333"
RPT_CONFLICT = "b4444444-4444-4444-8444-444444444444"
MDL_A = "c1111111-1111-4111-8111-111111111111"
MDL_B = "c2222222-2222-4222-8222-222222222222"
MDL_MISSING = "c9999999-9999-4999-8999-999999999999"
CAP_1 = "e1111111-1111-4111-8111-111111111111"
CAP_2 = "e2222222-2222-4222-8222-222222222222"
LINEAGE_TAG = "lineage-revenue-0001"


def _with_lineage(payload: dict, measure_name: str = "Revenue") -> dict:
    for part in payload["definition"]["parts"]:
        if part["path"] == "definition/tables/Sales.tmdl":
            text = base64.b64decode(part["payload"]).decode("utf-8")
            text = text.replace(
                f"measure {measure_name} =",
                f"measure {measure_name} =\n\t\tlineageTag: {LINEAGE_TAG}\n\t\tformatString: $#,##0.00\n\tmeasure {measure_name} =",
            )
            # The replace above can duplicate. Rebuild more carefully below if needed.
            part["payload"] = base64.b64encode(text.encode("utf-8")).decode("ascii")
    return payload


def _aggregated_amount_visual() -> dict:
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json",
        "name": "cardamountagg000009",
        "position": {"x": 700, "y": 540, "z": 1000, "height": 240, "width": 320, "tabOrder": 1000},
        "visual": {
            "visualType": "card",
            "query": {
                "queryState": {
                    "Y": {
                        "projections": [
                            {
                                "field": {
                                    "Aggregation": {
                                        "Expression": {
                                            "Column": {
                                                "Expression": {"SourceRef": {"Entity": "Sales"}},
                                                "Property": "Amount",
                                            }
                                        },
                                        "Function": 0,
                                    }
                                },
                                "queryRef": "Sum(Sales.Amount)",
                            }
                        ]
                    }
                }
            },
        },
    }


def _with_ambiguous_visual(payload: dict) -> dict:
    from platform_intelligence.report_definition_fixtures import _part, _visual

    payload["definition"]["parts"].append(
        _part(
            "definition/pages/salespage000000000001/visuals/cardambiguous000008/visual.json",
            _visual("cardambiguous000008", "card", 700, 540, "AmbiguousName", None),
        )
    )
    payload["definition"]["parts"].append(
        _part(
            "definition/pages/salespage000000000001/visuals/cardamountagg000009/visual.json",
            _aggregated_amount_visual(),
        )
    )
    return payload


def _model_b_tmdl(tag: str) -> dict:
    payload = tmdl_definition("Model B")
    for part in payload["definition"]["parts"]:
        if part["path"] != "definition/tables/Sales.tmdl":
            continue
        text = base64.b64decode(part["payload"]).decode("utf-8")
        text = text.replace(
            "\tmeasure Revenue = SUM(Sales[Amount])\n\t\tformatString: $#,##0.00\n",
            f"\tmeasure Revenue = SUM(Sales[Amount])\n\t\tlineageTag: {tag}\n\t\tformatString: $#,##0.00\n",
        )
        part["payload"] = base64.b64encode(text.encode("utf-8")).decode("ascii")
    return payload


def _remove_slicer(payload: dict) -> dict:
    payload["definition"]["parts"] = [
        part
        for part in payload["definition"]["parts"]
        if part["path"] != "definition/pages/salespage000000000001/visuals/slicerregion0000006/visual.json"
    ]
    return payload


def _lineage_tmdl(*, renamed: bool = False, cycle: bool = False) -> dict:
    payload = tmdl_definition("Model 1")
    for part in payload["definition"]["parts"]:
        if part["path"] != "definition/tables/Sales.tmdl":
            continue
        text = base64.b64decode(part["payload"]).decode("utf-8")
        text = text.replace(
            "\tmeasure Revenue = SUM(Sales[Amount])\n\t\tformatString: $#,##0.00\n",
            "\tmeasure Revenue = SUM(Sales[Amount])\n\t\tlineageTag: lineage-revenue-0001\n\t\tformatString: $#,##0.00\n"
            if not renamed
            else "\tmeasure 'Net Revenue' = SUM(Sales[Amount])\n\t\tlineageTag: lineage-revenue-0001\n\t\tformatString: $#,##0.00\n",
        )
        if cycle:
            text += "\n\tmeasure CycleA = [CycleB]\n\n\tmeasure CycleB = [CycleA]\n"
        text += "\n\tmeasure AmbiguousName = 1\n\tcolumn AmbiguousName\n\t\tdataType: string\n\t\tsourceColumn: AmbiguousName\n"
        text += "\n\tmeasure LiteralSafe = \"Sales[Fake]\" & [Revenue] // Sales[Comment]\n"
        text += "\n\tmeasure VarSafe = VAR Revenue = 1 RETURN [Cost]\n"
        text += "\n\tmeasure DynamicSafe = SELECTEDMEASURE()\n"
        part["payload"] = base64.b64encode(text.encode("utf-8")).decode("ascii")
    return payload


def persist_lineage_suite(runtime: Path, *, through: str | None = None) -> None:
    if runtime.exists() and through is None:
        shutil.rmtree(runtime)
    runtime.mkdir(parents=True, exist_ok=True)
    writer = FixtureWriter(runtime)
    writer.payload("powerbi.capacities", {"value": [{"id": CAP_1, "displayName": "Capacity 1", "sku": "F2", "state": "Active"}, {"id": CAP_2, "displayName": "Capacity 2", "sku": "F2", "state": "Active"}]}, T1)
    writer.payload(
        "fabric.admin_workspaces",
        {"workspaces": [
            {"id": WS_A, "displayName": "Lineage Workspace A", "type": "Workspace", "state": "Active", "capacityId": CAP_1},
            {"id": WS_B, "displayName": "Lineage Workspace B", "type": "Workspace", "state": "Active", "capacityId": CAP_1},
        ], "continuationToken": None, "continuationUri": None},
        T1,
    )
    writer.payload("fabric.report_definition", _with_ambiguous_visual(pbir_definition("Sales Performance", MDL_A)), T1, resource_id=RPT_SAME, workspace_id=WS_A)
    writer.payload("fabric.report_definition", pbir_definition("Operational Performance", MDL_A), T1, resource_id=RPT_CROSS, workspace_id=WS_B)
    writer.payload("fabric.report_definition", pbir_definition("Missing Model Report", MDL_MISSING), T1, resource_id=RPT_MISSING, workspace_id=WS_A)
    writer.payload("fabric.report_definition", pbir_definition("Conflict Report", MDL_A), T1, resource_id=RPT_CONFLICT, workspace_id=WS_A)
    writer.payload("fabric.semantic_model_definition", _lineage_tmdl(), T1, resource_id=MDL_A, workspace_id=WS_A)
    writer.payload("fabric.semantic_model_definition", _model_b_tmdl("lineage-revenue-b-0001"), T1, resource_id=MDL_B, workspace_id=WS_B)
    writer.payload(
        "powerbi.workspace_scanner",
        {
            "workspaces": [
                {
                    "id": WS_A,
                    "name": "Lineage Workspace A",
                    "capacityId": CAP_1,
                    "isOnDedicatedCapacity": True,
                    "datasets": [
                        {"id": MDL_A, "name": "Model 1", "tables": [{"name": "Sales", "columns": [{"name": "Amount"}], "measures": [{"name": "Revenue", "expression": "SUM(Sales[Amount])"}]}]},
                    ],
                    "reports": [
                        {"id": RPT_SAME, "name": "Sales Performance", "datasetId": MDL_A},
                        {"id": RPT_MISSING, "name": "Missing Model Report", "datasetId": MDL_MISSING},
                        {"id": RPT_CONFLICT, "name": "Conflict Report", "datasetId": MDL_B},
                    ],
                },
                {
                    "id": WS_B,
                    "name": "Lineage Workspace B",
                    "capacityId": CAP_1,
                    "isOnDedicatedCapacity": True,
                    "datasets": [{"id": MDL_B, "name": "Model B", "tables": [{"name": "Sales", "measures": [{"name": "Revenue"}]}]}],
                    "reports": [{"id": RPT_CROSS, "name": "Operational Performance", "datasetId": MDL_A, "datasetWorkspaceId": WS_A}],
                },
            ]
        },
        T1,
    )
    if through == T1:
        return
    writer.payload("fabric.semantic_model_definition", _lineage_tmdl(), T2, resource_id=MDL_A, workspace_id=WS_A)
    writer.payload("fabric.semantic_model_definition", _model_b_tmdl("lineage-revenue-b-0002"), T2, resource_id=MDL_B, workspace_id=WS_B)
    if through == T2:
        return
    writer.payload("fabric.admin_workspaces", {"workspaces": [
        {"id": WS_A, "displayName": "Lineage Workspace A", "type": "Workspace", "state": "Active", "capacityId": CAP_2},
        {"id": WS_B, "displayName": "Lineage Workspace B", "type": "Workspace", "state": "Active", "capacityId": CAP_1},
    ], "continuationToken": None, "continuationUri": None}, T3)
    writer.payload("fabric.semantic_model_definition", _lineage_tmdl(renamed=True, cycle=True), T3, resource_id=MDL_A, workspace_id=WS_A)
    writer.payload("fabric.report_definition", _remove_slicer(_with_ambiguous_visual(pbir_definition("Sales Performance", MDL_A, changed=True))), T3, resource_id=RPT_SAME, workspace_id=WS_A)
    if through == T3:
        return
    writer.payload("fabric.report_definition", {"status": "incomplete"}, T4, resource_id=RPT_SAME, workspace_id=WS_A, completeness="partial")
    writer.payload("fabric.semantic_model_definition", _lineage_tmdl(), T4, resource_id=MDL_A, workspace_id=WS_A, observed=T_LATE_OBSERVED)
    writer.payload("fabric.semantic_model_definition", tmdl_definition("Late Target"), T4, resource_id=MDL_MISSING, workspace_id=WS_A)


def main() -> int:
    project = Path(__file__).resolve().parents[1]
    runtime = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else project / "runtime" / "de06d-lineage-bronze"
    persist_lineage_suite(runtime)
    print(json.dumps({"baseline": BASELINE_ID, "runtime": str(runtime), "tenant": TENANT}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
