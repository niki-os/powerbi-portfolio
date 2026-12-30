"""Independent definition fixture conformance checks. Not a production parser."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

from platform_intelligence.definition_evidence import inspect_definition
from platform_intelligence.report_definition_fixtures import pbir_definition, pbir_legacy_definition
from platform_intelligence.semantic_model_definition_fixtures import tmdl_definition, tmsl_definition

SCHEMA_URLS = [
    "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
    "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.1.0/schema.json",
    "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
    "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json",
    "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json",
    "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
]


def _fetch_schema(url: str) -> dict | None:
    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError):
        return None


def _required_ok(payload: dict, schema: dict | None) -> bool:
    if not schema:
        return False
    required = schema.get("required") or []
    return all(key in payload for key in required)


def main(argv=None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    output = Path(args[0]) if args else Path("runtime/conformance.json")
    schemas = {url: _fetch_schema(url) for url in SCHEMA_URLS}
    pbir = inspect_definition(pbir_definition("Sales Performance", "a16f2a97-234f-0c76-a330-baca31659b4d"))
    legacy = inspect_definition(pbir_legacy_definition("a16f2a97-234f-0c76-a330-baca31659b4d"))
    tmdl = inspect_definition(tmdl_definition("Model 1"))
    tmsl = inspect_definition(tmsl_definition("Model 2"))
    pbir_parts = {part["path"]: part for part in pbir["parts"]}
    tmdl_parts = {part["path"]: part for part in tmdl["parts"]}
    tmsl_parts = {part["path"]: part for part in tmsl["parts"]}
    sales = tmdl_parts["definition/tables/Sales.tmdl"]["text"]
    relationships = tmdl_parts["definition/relationships.tmdl"]["text"]
    calendar = tmdl_parts["definition/tables/Calendar.tmdl"]["text"]
    bim = json.loads(tmsl_parts["model.bim"]["text"])
    tables = {table["name"]: table for table in bim["model"]["tables"]}
    columns = {(table, column["name"]) for table, item in tables.items() for column in item.get("columns") or []}
    relationship_ok = all(
        (rel["fromTable"], rel["fromColumn"]) in columns and (rel["toTable"], rel["toColumn"]) in columns
        for rel in bim["model"]["relationships"]
    )
    page = json.loads(pbir_parts["definition/pages/salespage000000000001/page.json"]["text"])
    visual = json.loads(pbir_parts["definition/pages/salespage000000000001/visuals/cardrevenue000000001/visual.json"]["text"])
    pages = json.loads(pbir_parts["definition/pages/pages.json"]["text"])
    pbir_meta = json.loads(pbir_parts["definition.pbir"]["text"])
    schema_results = {
        url: {
            "downloaded": schema is not None,
            "schema_id": None if schema is None else schema.get("$id") or schema.get("id"),
        }
        for url, schema in schemas.items()
    }
    required_checks = {
        "definition.pbir": _required_ok(pbir_meta, schemas[SCHEMA_URLS[0]]),
        "pages.json": _required_ok(pages, schemas[SCHEMA_URLS[2]]),
        "page.json": _required_ok(page, schemas[SCHEMA_URLS[3]]),
        "visual.json": _required_ok(visual, schemas[SCHEMA_URLS[4]]),
    }
    result = {
        "research_date": "2026-12-30",
        "jsonschema_installed": False,
        "official_schema_download": schema_results,
        "required_property_checks": required_checks,
        "pbir": {
            "json_syntax": pbir["status"] in {"complete", "partial"},
            "required_parts": all(path in pbir_parts for path in ("definition.pbir", "definition/report.json", "definition/pages/pages.json")),
            "page_order": pages.get("pageOrder"),
            "hidden_page": "HiddenInViewMode" in json.dumps(pbir_parts),
            "tooltip_page": any(json.loads(part["text"]).get("type") == "Tooltip" for path, part in pbir_parts.items() if path.endswith("/page.json") and part.get("text")),
            "drillthrough_page": any(json.loads(part["text"]).get("type") == "Drillthrough" for path, part in pbir_parts.items() if path.endswith("/page.json") and part.get("text")),
            "visual_measure": visual["visual"]["query"]["queryState"]["Y"]["projections"][0]["field"]["Measure"]["Property"] == "Revenue",
        },
        "pbir_legacy": {
            "json_syntax": legacy["status"] in {"complete", "partial"},
            "required_parts": all(path in {part["path"] for part in legacy["parts"]} for path in ("report.json", "definition.pbir")),
        },
        "tmdl": {
            "syntax_heuristic": tmdl["status"] == "complete",
            "deserialized": False,
            "ship_date": "column ShipDate" in sales,
            "active_relationship": "fromColumn: Sales.OrderDate" in relationships,
            "inactive_relationship": "fromColumn: Sales.ShipDate" in relationships and "isActive: false" in relationships,
            "hierarchy_column": "column: Year" in calendar and "column Year" in calendar,
            "calculation_group": "calculationGroup" in tmdl_parts["definition/tables/Time Intelligence.tmdl"]["text"],
            "role": "role RegionReaders" in tmdl_parts["definition/roles/RegionReaders.tmdl"]["text"],
        },
        "tmsl": {
            "json_syntax": tmsl["status"] in {"complete", "partial"},
            "compatibility_level": bim.get("compatibilityLevel"),
            "relationship_endpoints_exist": relationship_ok,
            "inactive_relationship": any(rel["name"] == "sales-ship-date" and rel["isActive"] is False for rel in bim["model"]["relationships"]),
            "role": bim["model"]["roles"][0]["name"] == "RegionReaders",
        },
        "limitations": [
            "jsonschema is not installed. Official schemas were downloaded where reachable and checked for required properties only.",
            "TMDL was reviewed against documented declarations. No official local TMDL deserializer was available, and XMLA dependencies were not installed.",
            "Valid JSON is not treated as complete TMSL conformance.",
            "No semantic model was executed.",
        ],
    }
    result["passed"] = (
        result["pbir"]["required_parts"]
        and result["pbir"]["visual_measure"]
        and result["pbir_legacy"]["required_parts"]
        and result["tmdl"]["ship_date"]
        and result["tmdl"]["inactive_relationship"]
        and result["tmsl"]["relationship_endpoints_exist"]
        and result["tmsl"]["inactive_relationship"]
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"passed": result["passed"], "schemas_downloaded": sum(1 for item in schema_results.values() if item["downloaded"])}, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
