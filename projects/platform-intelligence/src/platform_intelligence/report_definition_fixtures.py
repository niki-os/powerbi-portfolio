"""Fictional report definition fixtures using documented PBIR structures."""

from __future__ import annotations

import base64
import json


def _b64(payload) -> str:
    if isinstance(payload, (dict, list)):
        raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    elif isinstance(payload, str):
        raw = payload.encode("utf-8")
    else:
        raw = payload
    return base64.b64encode(raw).decode("ascii")


def _part(path: str, payload) -> dict:
    return {"path": path, "payload": _b64(payload), "payloadType": "InlineBase64"}


def _visual(name: str, visual_type: str, x: float, y: float, measure: str | None = None, column: str | None = None) -> dict:
    projections = {}
    if column:
        projections["Category"] = {
            "projections": [
                {
                    "field": {"Column": {"Expression": {"SourceRef": {"Entity": "Sales"}}, "Property": column}},
                    "queryRef": f"Sales.{column}",
                    "active": True,
                }
            ]
        }
    if measure:
        projections["Y"] = {
            "projections": [
                {
                    "field": {"Measure": {"Expression": {"SourceRef": {"Entity": "Sales"}}, "Property": measure}},
                    "queryRef": f"Sales.{measure}",
                }
            ]
        }
    visual = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": 1000, "height": 240, "width": 320, "tabOrder": 1000},
        "visual": {
            "visualType": visual_type,
            "query": {
                "queryState": projections,
                "sortDefinition": {
                    "sort": [
                        {
                            "field": {"Measure": {"Expression": {"SourceRef": {"Entity": "Sales"}}, "Property": measure or "Revenue"}},
                            "direction": "Descending",
                        }
                    ]
                },
            },
        },
        "filterConfig": {
            "filters": [
                {
                    "name": "RegionFilter",
                    "field": {"Column": {"Expression": {"SourceRef": {"Entity": "Sales"}}, "Property": "Region"}},
                    "type": "Categorical",
                    "howCreated": "User",
                }
            ]
        },
    }
    return visual


def pbir_definition(report_name: str, dataset_id: str, *, changed: bool = False) -> dict:
    page_one = "salespage000000000001"
    page_two = "detailpage00000000002"
    hidden = "hiddenpage00000000003"
    tooltip = "tooltippage0000000004"
    drill = "drillpage000000000005"
    visuals = [
        ("cardrevenue000000001", "card", 20, 20, "Revenue", None),
        ("bargrossprofit000002", "barChart", 360, 20, "Gross Profit", "Region"),
        ("linerevenue00000003", "lineChart", 20, 280, "Revenue", "OrderDate"),
        ("tablesales000000004", "tableEx", 360, 280, "Order Count", "Region"),
        ("matrixmargin0000005", "pivotTable", 20, 540, "Gross Margin", "Region"),
        ("slicerregion0000006", "slicer", 700, 20, None, "Region"),
    ]
    if changed:
        visuals.append(("cardcost00000000007", "card", 700, 280, "Cost", None))
    parts = [
        _part(
            "definition.pbir",
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
                "version": "4.0",
                "datasetReference": {"byConnection": {"connectionString": f"semanticmodelid={dataset_id}"}},
            },
        ),
        _part(
            "definition/report.json",
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.1.0/schema.json",
                "filterConfig": {
                    "filters": [
                        {
                            "name": "ReportRegion",
                            "field": {"Column": {"Expression": {"SourceRef": {"Entity": "Sales"}}, "Property": "Region"}},
                            "type": "Categorical",
                            "howCreated": "User",
                        }
                    ]
                },
            },
        ),
        _part("definition/version.json", {"version": "2.0.0"}),
        _part(
            "definition/pages/pages.json",
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
                "pageOrder": [page_one, page_two, hidden, tooltip, drill],
                "activePageName": page_one,
            },
        ),
    ]
    pages = [
        (page_one, report_name, "AlwaysVisible", None),
        (page_two, "Detail", "AlwaysVisible", None),
        (hidden, "Hidden Notes KINFIELD-SENTINEL-9f3a", "HiddenInViewMode", None),
        (tooltip, "Revenue Tooltip", "AlwaysVisible", "Tooltip"),
        (drill, "Region Drillthrough", "AlwaysVisible", "Drillthrough"),
    ]
    for page_name, display, visibility, page_type in pages:
        page = {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json",
            "name": page_name,
            "displayName": display,
            "displayOption": "FitToPage",
            "height": 720,
            "width": 1280,
            "visibility": visibility,
            "filterConfig": {
                "filters": [
                    {
                        "name": "PageRegion",
                        "field": {"Column": {"Expression": {"SourceRef": {"Entity": "Sales"}}, "Property": "Region"}},
                        "type": "Categorical",
                        "howCreated": "User",
                    }
                ]
            },
        }
        if page_type:
            page["type"] = page_type
            page["pageBinding"] = {"name": f"{page_name}-binding", "type": page_type}
        parts.append(_part(f"definition/pages/{page_name}/page.json", page))
        if page_name == page_one:
            for visual_name, visual_type, x, y, measure, column in visuals:
                parts.append(_part(f"definition/pages/{page_name}/visuals/{visual_name}/visual.json", _visual(visual_name, visual_type, x, y, measure, column)))
    parts.append(
        _part(
            "definition/bookmarks/bookmarks.json",
            {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/bookmarksMetadata/1.0.0/schema.json"},
        )
    )
    parts.append({"path": "definition/unknownPart.json", "payload": _b64({"note": "unknown fictional part"}), "payloadType": "InlineBase64"})
    return {"definition": {"format": "PBIR", "parts": parts, "simulatorNote": "Fictional PBIR definition"}}


def pbir_legacy_definition(dataset_id: str) -> dict:
    report = {
        "sections": [
            {
                "name": "legacysection0000001",
                "displayName": "Customer Overview",
                "ordinal": 0,
                "visualContainers": [
                    {
                        "config": json.dumps({"name": "legacyvisual00000001", "singleVisual": {"visualType": "card"}}),
                        "x": 20,
                        "y": 20,
                        "width": 200,
                        "height": 120,
                    }
                ],
            }
        ]
    }
    return {
        "definition": {
            "format": "PBIR-Legacy",
            "parts": [
                _part("report.json", report),
                _part(
                    "definition.pbir",
                    {
                        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
                        "version": "1.0",
                        "datasetReference": {"byConnection": {"connectionString": f"semanticmodelid={dataset_id}"}},
                    },
                ),
            ],
        }
    }
