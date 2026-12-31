"""Native definition and Scanner structural parsers.

Adapters decode persisted Bronze definition envelopes and produce a common
intermediate representation. They do not execute expressions, resolve external
references, or reconstruct missing native parts.
"""

from __future__ import annotations

import json
import re
from typing import Any

from platform_intelligence.definition_evidence import content_fingerprint, inspect_definition
from platform_intelligence.silver_v2 import PARSER_VERSION

MAX_PARTS = 400
MAX_OBJECTS = 20000
MAX_JSON_CHARS = 5_000_000

KNOWN_PBIR_PARTS = {
    "definition.pbir",
    "definition/report.json",
    "definition/version.json",
    "definition/pages/pages.json",
    "definition/bookmarks/bookmarks.json",
}
KNOWN_TMSL_PARTS = {"model.bim", "definition.pbism"}
KNOWN_TMDL_PREFIXES = (
    "definition/database.tmdl",
    "definition/model.tmdl",
    "definition/relationships.tmdl",
    "definition/expressions.tmdl",
    "definition/tables/",
    "definition/roles/",
    "definition/cultures/",
    "definition.pbism",
)


def empty_report() -> dict:
    return {
        "pages": [],
        "visuals": [],
        "filters": [],
        "sorts": [],
        "bookmarks": [],
        "field_references": [],
        "dataset_id": None,
        "unsupported": [],
        "limitations": [],
    }


def empty_model() -> dict:
    return {
        "tables": [],
        "columns": [],
        "measures": [],
        "partitions": [],
        "relationships": [],
        "hierarchies": [],
        "calculation_groups": [],
        "calculation_items": [],
        "roles": [],
        "table_permissions": [],
        "column_permissions": [],
        "expressions": [],
        "data_sources": [],
        "cultures": [],
        "unsupported": [],
        "limitations": [],
        "compatibility_level": None,
    }


def _bounded_json(value: Any) -> Any:
    encoded = json.dumps(value, default=str)
    if len(encoded) > MAX_JSON_CHARS:
        raise ValueError("oversized_json")
    return value


def _part_map(inspection: dict) -> dict[str, dict]:
    mapped = {}
    for part in inspection.get("parts") or []:
        path = part.get("path")
        if isinstance(path, str) and path not in mapped:
            mapped[path] = part
    return mapped


def parse_definition(payload: object, *, artifact_kind: str, completeness: str) -> dict:
    result = {
        "parser_version": PARSER_VERSION,
        "parser_status": "not_evaluated",
        "definition_format": None,
        "definition_fingerprint": None,
        "unsupported": [],
        "limitations": [],
        "report": empty_report(),
        "model": empty_model(),
        "parts_processed": 0,
        "bytes_processed": 0,
    }
    if completeness == "unauthorized":
        result["parser_status"] = "unauthorized"
        result["limitations"].append("unauthorized_definition")
        return result
    if completeness in {"failed", "pending"}:
        result["parser_status"] = completeness
        result["limitations"].append(f"{completeness}_definition")
        return result
    if not isinstance(payload, dict):
        result["parser_status"] = "incomplete"
        result["limitations"].append("missing_payload")
        return result
    definition = payload.get("definition") if isinstance(payload.get("definition"), dict) else None
    if definition is None:
        result["parser_status"] = "incomplete"
        result["limitations"].append("missing_definition_envelope")
        return result
    result["definition_format"] = definition.get("format")
    parts = definition.get("parts")
    if not isinstance(parts, list) or not parts:
        result["parser_status"] = "incomplete"
        result["limitations"].append("missing_parts")
        return result
    if len(parts) > MAX_PARTS:
        result["parser_status"] = "failed"
        result["limitations"].append("too_many_parts")
        return result
    try:
        inspection = inspect_definition(payload)
        fingerprint = content_fingerprint(payload)
    except Exception as exc:
        result["parser_status"] = "failed"
        result["limitations"].append(f"inspection_failed:{type(exc).__name__}")
        return result
    result["definition_fingerprint"] = fingerprint.get("fingerprint")
    result["limitations"].extend(inspection.get("limitations") or [])
    decoded_parts = []
    for part in inspection.get("parts") or []:
        result["parts_processed"] += 1
        result["bytes_processed"] += int(part.get("byte_length") or 0)
        if part.get("limitation") and part.get("limitation") not in {"malformed_json", "malformed_tmdl"}:
            result["unsupported"].append(f"part:{part.get('path')}:{part.get('limitation')}")
            continue
        decoded_parts.append(part)
    fmt = (definition.get("format") or "").upper()
    try:
        if artifact_kind == "report":
            if fmt == "PBIR":
                parsed = parse_pbir(decoded_parts)
            elif fmt in {"PBIR-LEGACY", "PBIR_LEGACY"}:
                parsed = parse_pbir_legacy(decoded_parts)
            else:
                result["parser_status"] = "unsupported"
                result["unsupported"].append(f"format:{definition.get('format')}")
                return result
            result["report"] = parsed
        else:
            if fmt == "TMDL":
                parsed = parse_tmdl(decoded_parts)
            elif fmt == "TMSL":
                parsed = parse_tmsl(decoded_parts)
            else:
                result["parser_status"] = "unsupported"
                result["unsupported"].append(f"format:{definition.get('format')}")
                return result
            result["model"] = parsed
        result["unsupported"].extend(parsed.get("unsupported") or [])
        result["limitations"].extend(parsed.get("limitations") or [])
    except Exception as exc:
        result["parser_status"] = "failed"
        result["limitations"].append(f"parser_exception:{type(exc).__name__}")
        return result
    if result["limitations"] or result["unsupported"] or inspection.get("status") != "complete":
        result["parser_status"] = "partial"
    else:
        result["parser_status"] = "parsed"
    return result


def parse_pbir(parts: list[dict]) -> dict:
    report = empty_report()
    by_path = {part.get("path"): part for part in parts}
    pages_meta = (by_path.get("definition/pages/pages.json") or {}).get("json") or {}
    page_order = list(pages_meta.get("pageOrder") or [])
    report_json = (by_path.get("definition/report.json") or {}).get("json") or {}
    report["dataset_id"] = _dataset_id_from_pbir((by_path.get("definition.pbir") or {}).get("json"))
    _collect_filters(report, report_json.get("filterConfig"), "report", None)
    bookmarks = (by_path.get("definition/bookmarks/bookmarks.json") or {}).get("json") or {}
    for item in bookmarks.get("items") or bookmarks.get("bookmarks") or []:
        if isinstance(item, dict):
            report["bookmarks"].append({"name": item.get("name") or item.get("displayName"), "acquisition_status": "acquired"})
    page_names = []
    for path, part in by_path.items():
        if not isinstance(path, str):
            continue
        match = re.fullmatch(r"definition/pages/([^/]+)/page\.json", path)
        if match:
            page_names.append(match.group(1))
    ordered = [name for name in page_order if name in page_names] + [name for name in page_names if name not in page_order]
    if not ordered:
        report["limitations"].append("missing_page_parts")
    for index, page_name in enumerate(ordered):
        page_part = by_path.get(f"definition/pages/{page_name}/page.json") or {}
        page = page_part.get("json")
        if not isinstance(page, dict):
            report["limitations"].append(f"unreadable_page:{page_name}")
            continue
        native_name = page.get("name") or page_name
        report["pages"].append(
            {
                "page_name": native_name,
                "display_name": page.get("displayName"),
                "page_order": page_order.index(page_name) if page_name in page_order else index,
                "visibility_state": page.get("visibility"),
                "page_width": _as_int(page.get("width")),
                "page_height": _as_int(page.get("height")),
                "page_type": page.get("type"),
                "part_path": f"definition/pages/{page_name}/page.json",
            }
        )
        _collect_filters(report, page.get("filterConfig"), "page", native_name)
        for path, part in by_path.items():
            visual_match = re.fullmatch(rf"definition/pages/{re.escape(page_name)}/visuals/([^/]+)/visual\.json", path or "")
            if not visual_match:
                continue
            visual = part.get("json")
            if not isinstance(visual, dict):
                report["limitations"].append(f"unreadable_visual:{path}")
                continue
            visual_name = visual.get("name") or visual_match.group(1)
            position = visual.get("position") or {}
            visual_body = visual.get("visual") or {}
            report["visuals"].append(
                {
                    "page_name": native_name,
                    "visual_name": visual_name,
                    "visual_type": visual_body.get("visualType"),
                    "position_x": _as_float(position.get("x")),
                    "position_y": _as_float(position.get("y")),
                    "visual_width": _as_float(position.get("width")),
                    "visual_height": _as_float(position.get("height")),
                    "part_path": path,
                }
            )
            _collect_filters(report, visual.get("filterConfig"), "visual", f"{native_name}/{visual_name}")
            _collect_visual_fields(report, native_name, visual_name, visual_body)
            _collect_sorts(report, native_name, visual_name, visual_body)
    for path, part in by_path.items():
        if path in KNOWN_PBIR_PARTS:
            continue
        if isinstance(path, str) and (
            re.fullmatch(r"definition/pages/[^/]+/page\.json", path)
            or re.fullmatch(r"definition/pages/[^/]+/visuals/[^/]+/visual\.json", path)
        ):
            continue
        report["unsupported"].append(f"part:{path}")
        if part.get("json") is None and part.get("text"):
            report["unsupported"].append(f"non_json_part:{path}")
    _enforce_object_limit(report)
    return report


def parse_pbir_legacy(parts: list[dict]) -> dict:
    report = empty_report()
    by_path = {part.get("path"): part for part in parts}
    report_json = (by_path.get("report.json") or {}).get("json")
    report["dataset_id"] = _dataset_id_from_pbir((by_path.get("definition.pbir") or {}).get("json"))
    if not isinstance(report_json, dict):
        report["limitations"].append("missing_legacy_report_json")
        return report
    _collect_filters(report, report_json.get("filterConfig") or report_json.get("filters"), "report", None)
    for bookmark in report_json.get("bookmarks") or []:
        if isinstance(bookmark, dict):
            report["bookmarks"].append({"name": bookmark.get("name") or bookmark.get("displayName"), "acquisition_status": "acquired"})
    for index, section in enumerate(report_json.get("sections") or []):
        if not isinstance(section, dict):
            continue
        page_name = section.get("name") or f"section-{index}"
        report["pages"].append(
            {
                "page_name": page_name,
                "display_name": section.get("displayName"),
                "page_order": section.get("ordinal") if isinstance(section.get("ordinal"), int) else index,
                "visibility_state": "HiddenInViewMode" if section.get("visibility") == 1 else section.get("visibility"),
                "page_width": _as_int(section.get("width")),
                "page_height": _as_int(section.get("height")),
                "page_type": section.get("type"),
                "part_path": "report.json",
            }
        )
        _collect_filters(report, section.get("filterConfig") or section.get("filters"), "page", page_name)
        for visual_index, container in enumerate(section.get("visualContainers") or []):
            if not isinstance(container, dict):
                continue
            config = container.get("config")
            parsed_config = None
            if isinstance(config, str):
                try:
                    parsed_config = json.loads(config)
                except json.JSONDecodeError:
                    report["limitations"].append("malformed_legacy_visual_config")
                    parsed_config = {}
            elif isinstance(config, dict):
                parsed_config = config
            else:
                parsed_config = {}
            single = parsed_config.get("singleVisual") or {}
            visual_name = parsed_config.get("name") or f"visual-{visual_index}"
            report["visuals"].append(
                {
                    "page_name": page_name,
                    "visual_name": visual_name,
                    "visual_type": single.get("visualType"),
                    "position_x": _as_float(container.get("x")),
                    "position_y": _as_float(container.get("y")),
                    "visual_width": _as_float(container.get("width")),
                    "visual_height": _as_float(container.get("height")),
                    "part_path": "report.json",
                }
            )
            _collect_filters(report, container.get("filters") or parsed_config.get("filters"), "visual", f"{page_name}/{visual_name}")
            _collect_legacy_fields(report, page_name, visual_name, single)
    for path in by_path:
        if path not in {"report.json", "definition.pbir"}:
            report["unsupported"].append(f"part:{path}")
    report["unsupported"].append("legacy_format:PBIR-Legacy")
    _enforce_object_limit(report)
    return report


def parse_tmsl(parts: list[dict]) -> dict:
    model = empty_model()
    by_path = {part.get("path"): part for part in parts}
    bim = (by_path.get("model.bim") or {}).get("json")
    if not isinstance(bim, dict):
        model["limitations"].append("missing_model_bim")
        return model
    _bounded_json(bim)
    model["compatibility_level"] = bim.get("compatibilityLevel")
    body = bim.get("model") if isinstance(bim.get("model"), dict) else bim
    if body.get("culture"):
        model["cultures"].append({"name": body.get("culture")})
    for culture in body.get("cultures") or []:
        if isinstance(culture, dict) and culture.get("name"):
            model["cultures"].append({"name": culture.get("name")})
    for expression in body.get("expressions") or []:
        if isinstance(expression, dict):
            model["expressions"].append(
                {
                    "owner_kind": "shared",
                    "owner_name": expression.get("name"),
                    "expression_kind": "shared_m" if (expression.get("kind") or "m") == "m" else str(expression.get("kind")),
                    "expression_text": _expression_text(expression.get("expression")),
                }
            )
            _maybe_data_source(model, expression.get("expression"), expression.get("name"))
    for table in body.get("tables") or []:
        _consume_tmsl_table(model, table)
    for relationship in body.get("relationships") or []:
        if isinstance(relationship, dict):
            model["relationships"].append(_relationship_from_tmsl(relationship))
    for role in body.get("roles") or []:
        _consume_tmsl_role(model, role)
    for path in by_path:
        if path not in KNOWN_TMSL_PARTS:
            model["unsupported"].append(f"part:{path}")
    _enforce_object_limit(model)
    return model


def parse_tmdl(parts: list[dict]) -> dict:
    model = empty_model()
    for part in parts:
        path = part.get("path") or ""
        text = part.get("text")
        if not isinstance(text, str):
            if path.endswith(".tmdl"):
                model["limitations"].append(f"undecoded_tmdl:{path}")
            continue
        if path == "definition.pbism" or path.endswith(".json"):
            continue
        if not path.endswith(".tmdl"):
            if path not in {"definition.pbism"}:
                model["unsupported"].append(f"part:{path}")
            continue
        if not any(path == prefix or path.startswith(prefix) for prefix in KNOWN_TMDL_PREFIXES):
            model["unsupported"].append(f"part:{path}")
        try:
            _parse_tmdl_text(text, model, path)
        except Exception:
            model["limitations"].append(f"tmdl_parse_failed:{path}")
    _enforce_object_limit(model)
    return model


def parse_scanner_model(dataset: dict) -> dict:
    model = empty_model()
    if not isinstance(dataset, dict):
        model["limitations"].append("invalid_scanner_dataset")
        return model
    for expression in dataset.get("expressions") or []:
        if isinstance(expression, dict):
            model["expressions"].append(
                {
                    "owner_kind": "shared",
                    "owner_name": expression.get("name"),
                    "expression_kind": "shared_m",
                    "expression_text": _expression_text(expression.get("expression")),
                }
            )
    for usage in dataset.get("datasourceUsages") or []:
        if isinstance(usage, dict):
            model["data_sources"].append(
                {
                    "gateway_id": usage.get("gatewayId") or usage.get("datasourceInstanceId"),
                    "connection_details": usage.get("datasourceInstanceId") or usage.get("datasourceType"),
                }
            )
    for table in dataset.get("tables") or []:
        if not isinstance(table, dict) or not table.get("name"):
            continue
        table_name = table["name"]
        model["tables"].append(
            {
                "table_name": table_name,
                "description": table.get("description"),
                "is_hidden": table.get("isHidden"),
                "is_calculated": bool(table.get("source")) and not table.get("columns") is None and "calculated" in str(table.get("source") or "").lower(),
            }
        )
        source = table.get("source")
        if isinstance(source, list):
            for item in source:
                if isinstance(item, dict) and item.get("expression"):
                    model["partitions"].append(
                        {
                            "table_name": table_name,
                            "partition_name": item.get("name") or f"{table_name}-scanner",
                            "partition_mode": item.get("mode"),
                            "expression_text": _expression_text(item.get("expression")),
                            "expression_kind": "partition_m",
                        }
                    )
        elif isinstance(source, str) and source:
            model["expressions"].append(
                {
                    "owner_kind": "table",
                    "owner_name": table_name,
                    "expression_kind": "scanner_table_source",
                    "expression_text": source,
                }
            )
        for column in table.get("columns") or []:
            if isinstance(column, dict) and column.get("name"):
                model["columns"].append(
                    {
                        "table_name": table_name,
                        "column_name": column.get("name"),
                        "data_type": column.get("dataType"),
                        "is_hidden": column.get("isHidden"),
                        "format_string": column.get("formatString"),
                        "source_column": column.get("sourceColumn") or column.get("name"),
                        "is_calculated": bool(column.get("expression")),
                        "expression_text": _expression_text(column.get("expression")),
                        "lineage_tag": column.get("lineageTag"),
                    }
                )
        for measure in table.get("measures") or []:
            if isinstance(measure, dict) and measure.get("name"):
                model["measures"].append(
                    {
                        "table_name": table_name,
                        "measure_name": measure.get("name"),
                        "description": measure.get("description"),
                        "display_folder": measure.get("displayFolder"),
                        "format_string": measure.get("formatString"),
                        "is_hidden": measure.get("isHidden"),
                        "expression_text": _expression_text(measure.get("expression")),
                        "lineage_tag": measure.get("lineageTag"),
                    }
                )
    for relationship in dataset.get("relationships") or []:
        if isinstance(relationship, dict):
            model["relationships"].append(_relationship_from_tmsl(relationship))
    for role in dataset.get("roles") or []:
        _consume_tmsl_role(model, role)
    _enforce_object_limit(model)
    return model


def _consume_tmsl_table(model: dict, table: object) -> None:
    if not isinstance(table, dict) or not table.get("name"):
        return
    table_name = table["name"]
    partitions = table.get("partitions") or []
    calculated = any(
        isinstance(part, dict) and str(((part.get("source") or {}).get("type") if isinstance(part.get("source"), dict) else "")).lower() == "calculated"
        for part in partitions
    )
    model["tables"].append(
        {
            "table_name": table_name,
            "description": table.get("description"),
            "is_hidden": table.get("isHidden"),
            "is_calculated": calculated,
        }
    )
    if table.get("calculationGroup"):
        group = table["calculationGroup"] if isinstance(table["calculationGroup"], dict) else {}
        model["calculation_groups"].append({"table_name": table_name, "calculation_group_name": table_name, "precedence": group.get("precedence")})
        for item in group.get("calculationItems") or []:
            if isinstance(item, dict) and item.get("name"):
                model["calculation_items"].append(
                    {
                        "calculation_group_name": table_name,
                        "calculation_item_name": item.get("name"),
                        "precedence": group.get("precedence"),
                        "expression_text": _expression_text(item.get("expression")),
                        "format_expression": _expression_text(item.get("formatStringDefinition")),
                    }
                )
    for column in table.get("columns") or []:
        if not isinstance(column, dict) or not column.get("name"):
            continue
        column_type = (column.get("type") or "").lower()
        calculated_column = column_type == "calculated" or bool(column.get("expression"))
        model["columns"].append(
            {
                "table_name": table_name,
                "column_name": column.get("name"),
                "data_type": column.get("dataType"),
                "is_hidden": column.get("isHidden"),
                "format_string": column.get("formatString"),
                "source_column": column.get("sourceColumn"),
                "is_calculated": calculated_column,
                "expression_text": _expression_text(column.get("expression")),
                "column_type": column.get("type") or ("calculated" if calculated_column else "data"),
                "lineage_tag": column.get("lineageTag"),
            }
        )
    for measure in table.get("measures") or []:
        if isinstance(measure, dict) and measure.get("name"):
            model["measures"].append(
                {
                    "table_name": table_name,
                    "measure_name": measure.get("name"),
                    "description": measure.get("description"),
                    "display_folder": measure.get("displayFolder"),
                    "format_string": measure.get("formatString"),
                    "is_hidden": measure.get("isHidden"),
                    "expression_text": _expression_text(measure.get("expression")),
                    "lineage_tag": measure.get("lineageTag"),
                }
            )
    for partition in partitions:
        if not isinstance(partition, dict) or not partition.get("name"):
            continue
        source = partition.get("source") if isinstance(partition.get("source"), dict) else {}
        source_type = source.get("type") or partition.get("sourceType")
        expression = source.get("expression") if source else partition.get("expression")
        model["partitions"].append(
            {
                "table_name": table_name,
                "partition_name": partition.get("name"),
                "partition_mode": partition.get("mode"),
                "source_type": source_type,
                "expression_text": _expression_text(expression),
                "expression_kind": "partition_calculated" if str(source_type).lower() == "calculated" else "partition_m",
            }
        )
        _maybe_data_source(model, expression, partition.get("name"))
    for hierarchy in table.get("hierarchies") or []:
        if isinstance(hierarchy, dict) and hierarchy.get("name"):
            levels = []
            for level in hierarchy.get("levels") or []:
                if isinstance(level, dict):
                    levels.append({"name": level.get("name"), "column": level.get("column")})
            model["hierarchies"].append({"table_name": table_name, "hierarchy_name": hierarchy.get("name"), "levels": levels})


def _consume_tmsl_role(model: dict, role: object) -> None:
    if not isinstance(role, dict) or not role.get("name"):
        return
    model["roles"].append({"role_name": role.get("name"), "model_permission": role.get("modelPermission")})
    for permission in role.get("tablePermissions") or []:
        if not isinstance(permission, dict):
            continue
        table_name = permission.get("name") or permission.get("table")
        if not table_name:
            continue
        model["table_permissions"].append(
            {
                "role_name": role.get("name"),
                "table_name": table_name,
                "filter_expression": _expression_text(permission.get("filterExpression")),
            }
        )
        for column_permission in permission.get("columnPermissions") or []:
            if isinstance(column_permission, dict):
                model["column_permissions"].append(
                    {
                        "role_name": role.get("name"),
                        "table_name": table_name,
                        "column_name": column_permission.get("name"),
                        "metadata_permission": column_permission.get("metadataPermission"),
                    }
                )
        if permission.get("metadataPermission") and not permission.get("columnPermissions"):
            model["column_permissions"].append(
                {
                    "role_name": role.get("name"),
                    "table_name": table_name,
                    "column_name": None,
                    "metadata_permission": permission.get("metadataPermission"),
                }
            )


def _relationship_from_tmsl(relationship: dict) -> dict:
    from_table = relationship.get("fromTable")
    from_column = relationship.get("fromColumn")
    to_table = relationship.get("toTable")
    to_column = relationship.get("toColumn")
    if isinstance(from_column, str) and "." in from_column and not from_table:
        from_table, from_column = from_column.split(".", 1)
    if isinstance(to_column, str) and "." in to_column and not to_table:
        to_table, to_column = to_column.split(".", 1)
    active = relationship.get("isActive")
    return {
        "relationship_name": relationship.get("name") or f"{from_table}.{from_column}->{to_table}.{to_column}",
        "from_table": from_table,
        "from_column": from_column,
        "to_table": to_table,
        "to_column": to_column,
        "from_cardinality": relationship.get("fromCardinality"),
        "to_cardinality": relationship.get("toCardinality"),
        "cross_filter_behavior": relationship.get("crossFilteringBehavior"),
        "is_active": active if isinstance(active, bool) else None,
        "active_state_present": "isActive" in relationship,
    }


def _parse_tmdl_text(text: str, model: dict, path: str) -> None:
    lines = text.splitlines()
    index = 0
    current_table = None
    current_role = None
    while index < len(lines):
        raw = lines[index]
        stripped = raw.strip()
        if not stripped or stripped.startswith("///"):
            index += 1
            continue
        indent = _indent(raw)
        if indent == 0:
            kind, name, remainder = _object_header(stripped)
            if kind == "table":
                current_table = name
                current_role = None
                model["tables"].append({"table_name": name, "description": None, "is_hidden": False, "is_calculated": False, "part_path": path})
            elif kind == "relationship":
                current_table = None
                rel = {"relationship_name": name, "from_table": None, "from_column": None, "to_table": None, "to_column": None, "from_cardinality": None, "to_cardinality": None, "cross_filter_behavior": None, "is_active": None, "active_state_present": False}
                index = _consume_tmdl_properties(lines, index + 1, 1, rel, model, kind="relationship")
                _normalize_relationship_endpoints(rel)
                model["relationships"].append(rel)
                continue
            elif kind == "role":
                current_role = name
                current_table = None
                model["roles"].append({"role_name": name, "model_permission": None})
            elif kind == "expression":
                expr, index = _consume_assignment(lines, index, remainder)
                model["expressions"].append({"owner_kind": "shared", "owner_name": name, "expression_kind": "shared_m", "expression_text": expr})
                _maybe_data_source(model, expr, name)
                continue
            elif kind == "cultureInfo":
                model["cultures"].append({"name": name})
            elif kind in {"model", "database"}:
                pass
            elif kind:
                model["unsupported"].append(f"tmdl_root:{kind}:{path}")
            index += 1
            continue
        if current_table and indent == 1:
            kind, name, remainder = _object_header(stripped)
            table = next((item for item in model["tables"] if item["table_name"] == current_table), None)
            if stripped == "isHidden" and table:
                table["is_hidden"] = True
                index += 1
                continue
            if stripped.startswith("description:") and table:
                table["description"] = stripped.split(":", 1)[1].strip()
                index += 1
                continue
            if kind == "measure":
                expr, index = _consume_assignment(lines, index, remainder)
                measure = {"table_name": current_table, "measure_name": name, "description": None, "display_folder": None, "format_string": None, "is_hidden": False, "expression_text": expr, "lineage_tag": None}
                index = _consume_tmdl_properties(lines, index, 2, measure, model, kind="measure")
                model["measures"].append(measure)
                continue
            if kind == "column":
                calculated = "=" in stripped
                expr = None
                if calculated:
                    expr, index = _consume_assignment(lines, index, remainder)
                else:
                    index += 1
                column = {"table_name": current_table, "column_name": name, "data_type": None, "is_hidden": False, "format_string": None, "source_column": None, "is_calculated": calculated, "expression_text": expr, "column_type": "calculated" if calculated else "data", "lineage_tag": None}
                index = _consume_tmdl_properties(lines, index, 2, column, model, kind="column")
                model["columns"].append(column)
                continue
            if kind == "partition":
                source_type = None
                if "=" in stripped:
                    source_type = remainder.strip() or None
                partition = {"table_name": current_table, "partition_name": name, "partition_mode": None, "source_type": source_type, "expression_text": None, "expression_kind": "partition_calculated" if source_type == "calculated" else "partition_m"}
                index += 1
                index = _consume_partition_body(lines, index, partition, model)
                if source_type == "calculated" and table:
                    table["is_calculated"] = True
                model["partitions"].append(partition)
                _maybe_data_source(model, partition.get("expression_text"), name)
                continue
            if kind == "hierarchy":
                hierarchy = {"table_name": current_table, "hierarchy_name": name, "levels": []}
                index += 1
                index = _consume_hierarchy(lines, index, hierarchy)
                model["hierarchies"].append(hierarchy)
                continue
            if kind == "calculationGroup" or stripped.startswith("calculationGroup"):
                group = {"table_name": current_table, "calculation_group_name": current_table, "precedence": None}
                index += 1
                index = _consume_calculation_group(lines, index, group, model)
                model["calculation_groups"].append(group)
                continue
            if ":" in stripped or stripped in {"isHidden", "isKey"}:
                index += 1
                continue
            model["unsupported"].append(f"tmdl_table_child:{stripped}:{path}")
            index += 1
            continue
        if current_role and indent == 1:
            if stripped.startswith("modelPermission:"):
                role = next((item for item in model["roles"] if item["role_name"] == current_role), None)
                if role:
                    role["model_permission"] = stripped.split(":", 1)[1].strip()
                index += 1
                continue
            kind, name, remainder = _object_header(stripped)
            if kind == "tablePermission":
                permission = {"role_name": current_role, "table_name": name, "filter_expression": remainder[1:].strip() if remainder.startswith("=") else None}
                index += 1
                while index < len(lines) and _indent(lines[index]) >= 2:
                    child = lines[index].strip()
                    if child.startswith("metadataPermission:"):
                        model["column_permissions"].append({"role_name": current_role, "table_name": name, "column_name": None, "metadata_permission": child.split(":", 1)[1].strip()})
                    index += 1
                model["table_permissions"].append(permission)
                continue
            index += 1
            continue
        index += 1


def _consume_tmdl_properties(lines: list[str], index: int, indent: int, target: dict, model: dict, *, kind: str) -> int:
    while index < len(lines):
        raw = lines[index]
        stripped = raw.strip()
        if not stripped or stripped.startswith("///"):
            index += 1
            continue
        if _indent(raw) < indent:
            break
        if _indent(raw) > indent:
            index += 1
            continue
        if stripped == "isHidden":
            target["is_hidden"] = True
        elif stripped == "isActive":
            target["is_active"] = True
            target["active_state_present"] = True
        elif stripped.startswith("isActive:"):
            target["active_state_present"] = True
            target["is_active"] = stripped.split(":", 1)[1].strip().lower() == "true"
        elif stripped.startswith("dataType:"):
            target["data_type"] = stripped.split(":", 1)[1].strip()
        elif stripped.startswith("formatString:"):
            target["format_string"] = stripped.split(":", 1)[1].strip()
        elif stripped.startswith("displayFolder:"):
            target["display_folder"] = stripped.split(":", 1)[1].strip()
        elif stripped.startswith("lineageTag:"):
            target["lineage_tag"] = stripped.split(":", 1)[1].strip()
        elif stripped.startswith("sourceColumn:"):
            target["source_column"] = stripped.split(":", 1)[1].strip()
        elif stripped.startswith("fromColumn:"):
            target["from_column_ref"] = stripped.split(":", 1)[1].strip()
        elif stripped.startswith("toColumn:"):
            target["to_column_ref"] = stripped.split(":", 1)[1].strip()
        elif stripped.startswith("fromCardinality:"):
            target["from_cardinality"] = stripped.split(":", 1)[1].strip()
        elif stripped.startswith("toCardinality:"):
            target["to_cardinality"] = stripped.split(":", 1)[1].strip()
        elif stripped.startswith("crossFilteringBehavior:"):
            target["cross_filter_behavior"] = stripped.split(":", 1)[1].strip()
        elif stripped.startswith("formatStringDefinition"):
            expr, index = _consume_assignment(lines, index, stripped.split("=", 1)[1] if "=" in stripped else "")
            target["format_expression"] = expr
            continue
        elif stripped.startswith("annotation "):
            pass
        elif ":" in stripped or stripped in {"isKey"}:
            pass
        else:
            model["unsupported"].append(f"tmdl_{kind}_property:{stripped}")
        index += 1
    return index


def _consume_partition_body(lines: list[str], index: int, partition: dict, model: dict) -> int:
    while index < len(lines):
        raw = lines[index]
        stripped = raw.strip()
        if not stripped or stripped.startswith("///"):
            index += 1
            continue
        if _indent(raw) < 2:
            break
        if stripped.startswith("mode:"):
            partition["partition_mode"] = stripped.split(":", 1)[1].strip()
            index += 1
            continue
        if stripped.startswith("source"):
            remainder = stripped.split("=", 1)[1] if "=" in stripped else ""
            expr, index = _consume_assignment(lines, index, remainder)
            partition["expression_text"] = expr
            continue
        index += 1
    return index


def _consume_hierarchy(lines: list[str], index: int, hierarchy: dict) -> int:
    current_level = None
    while index < len(lines):
        raw = lines[index]
        stripped = raw.strip()
        if not stripped or stripped.startswith("///"):
            index += 1
            continue
        if _indent(raw) < 2:
            break
        if stripped.startswith("level "):
            current_level = {"name": _unquote(stripped.split(" ", 1)[1]), "column": None}
            hierarchy["levels"].append(current_level)
        elif stripped.startswith("column:") and current_level is not None:
            current_level["column"] = stripped.split(":", 1)[1].strip()
        index += 1
    return index


def _consume_calculation_group(lines: list[str], index: int, group: dict, model: dict) -> int:
    while index < len(lines):
        raw = lines[index]
        stripped = raw.strip()
        if not stripped or stripped.startswith("///"):
            index += 1
            continue
        if _indent(raw) < 2:
            break
        if stripped.startswith("precedence:"):
            group["precedence"] = _as_int(stripped.split(":", 1)[1].strip())
            index += 1
            continue
        if stripped.startswith("calculationItem "):
            header = stripped[len("calculationItem ") :]
            name, remainder = _split_assignment(header)
            expr, index = _consume_assignment(lines, index, remainder)
            item = {"calculation_group_name": group["calculation_group_name"], "calculation_item_name": name, "precedence": group.get("precedence"), "expression_text": expr, "format_expression": None}
            while index < len(lines) and (_indent(lines[index]) >= 3 or not lines[index].strip()):
                child = lines[index].strip()
                if child.startswith("formatStringDefinition"):
                    fmt, index = _consume_assignment(lines, index, child.split("=", 1)[1] if "=" in child else "")
                    item["format_expression"] = fmt
                    continue
                if _indent(lines[index]) < 3 and lines[index].strip():
                    break
                index += 1
            model["calculation_items"].append(item)
            continue
        index += 1
    return index


def _consume_assignment(lines: list[str], index: int, remainder: str) -> tuple[str, int]:
    collected = [remainder.strip()] if remainder and remainder.strip() else []
    start_indent = _indent(lines[index])
    index += 1
    if collected:
        return collected[0], index
    while index < len(lines):
        raw = lines[index]
        if not raw.strip():
            if collected:
                collected.append("")
            index += 1
            continue
        if _indent(raw) <= start_indent:
            break
        collected.append(raw.strip())
        index += 1
    text = "\n".join(collected).strip()
    return text, index


def _object_header(stripped: str) -> tuple[str | None, str | None, str]:
    if stripped.startswith("calculationGroup"):
        return "calculationGroup", None, ""
    match = re.match(r"^([A-Za-z]+)\s+(.+)$", stripped)
    if not match:
        return None, None, ""
    kind = match.group(1)
    rest = match.group(2)
    name, remainder = _split_assignment(rest)
    return kind, name, remainder


def _split_assignment(rest: str) -> tuple[str, str]:
    if rest.startswith("'"):
        end = rest.find("'", 1)
        while end != -1 and end + 1 < len(rest) and rest[end + 1] == "'":
            end = rest.find("'", end + 2)
        if end != -1:
            name = rest[1:end].replace("''", "'")
            remainder = rest[end + 1 :].strip()
            if remainder.startswith("="):
                remainder = remainder[1:].strip()
            return name, remainder
    if "=" in rest:
        left, right = rest.split("=", 1)
        return _unquote(left.strip()), right.strip()
    return _unquote(rest.strip()), ""


def _unquote(name: str) -> str:
    name = name.strip()
    if len(name) >= 2 and name[0] == "'" and name[-1] == "'":
        return name[1:-1].replace("''", "'")
    return name


def _normalize_relationship_endpoints(rel: dict) -> None:
    for side in ("from", "to"):
        ref = rel.pop(f"{side}_column_ref", None)
        if isinstance(ref, str) and "." in ref:
            table, column = ref.split(".", 1)
            rel[f"{side}_table"] = _unquote(table)
            rel[f"{side}_column"] = _unquote(column)


def _collect_filters(report: dict, config: object, scope: str, owner: str | None) -> None:
    filters = []
    if isinstance(config, dict):
        filters = config.get("filters") or []
    elif isinstance(config, list):
        filters = config
    elif isinstance(config, str):
        try:
            parsed = json.loads(config)
            filters = parsed if isinstance(parsed, list) else (parsed.get("filters") or [])
        except json.JSONDecodeError:
            report["limitations"].append(f"malformed_filter:{scope}")
            return
    for item in filters:
        if not isinstance(item, dict):
            continue
        report["filters"].append({"filter_name": item.get("name") or item.get("displayName"), "filter_scope": scope, "owner": owner, "filter_type": item.get("type")})


def _collect_visual_fields(report: dict, page_name: str, visual_name: str, visual_body: dict) -> None:
    query_state = ((visual_body.get("query") or {}).get("queryState") or {})
    if not isinstance(query_state, dict):
        return
    for role, payload in query_state.items():
        projections = payload.get("projections") if isinstance(payload, dict) else None
        for projection in projections or []:
            if not isinstance(projection, dict):
                continue
            field = projection.get("field") or {}
            kind, entity, prop = _field_parts(field)
            report["field_references"].append(
                {
                    "page_name": page_name,
                    "visual_name": visual_name,
                    "query_ref": projection.get("queryRef"),
                    "referenced_entity_name": entity,
                    "referenced_property_name": prop,
                    "reference_kind": kind or role,
                    "resolution_status": "preserved_unbound" if entity or prop else "unresolved",
                }
            )


def _collect_legacy_fields(report: dict, page_name: str, visual_name: str, single: dict) -> None:
    projections = single.get("projections") or {}
    if isinstance(projections, dict):
        for role, items in projections.items():
            for item in items or []:
                query_ref = item.get("queryRef") if isinstance(item, dict) else None
                entity, prop = (None, None)
                if isinstance(query_ref, str) and "." in query_ref:
                    entity, prop = query_ref.split(".", 1)
                report["field_references"].append(
                    {
                        "page_name": page_name,
                        "visual_name": visual_name,
                        "query_ref": query_ref,
                        "referenced_entity_name": entity,
                        "referenced_property_name": prop,
                        "reference_kind": role,
                        "resolution_status": "preserved_unbound" if query_ref else "unresolved",
                    }
                )


def _collect_sorts(report: dict, page_name: str, visual_name: str, visual_body: dict) -> None:
    sorts = ((visual_body.get("query") or {}).get("sortDefinition") or {}).get("sort") or []
    for item in sorts:
        if isinstance(item, dict):
            report["sorts"].append({"page_name": page_name, "visual_name": visual_name, "sort_direction": item.get("direction")})


def _field_parts(field: dict) -> tuple[str | None, str | None, str | None]:
    for kind in ("Column", "Measure", "Hierarchy", "HierarchyLevel"):
        body = field.get(kind)
        if isinstance(body, dict):
            entity = (((body.get("Expression") or {}).get("SourceRef") or {}).get("Entity"))
            return kind.lower(), entity, body.get("Property")
    aggregation = field.get("Aggregation")
    if isinstance(aggregation, dict):
        expression = aggregation.get("Expression") if isinstance(aggregation.get("Expression"), dict) else {}
        nested_column = expression.get("Column") if isinstance(expression.get("Column"), dict) else None
        if nested_column:
            entity = (((nested_column.get("Expression") or {}).get("SourceRef") or {}).get("Entity"))
            return "aggregation", entity, nested_column.get("Property")
        entity = ((expression.get("SourceRef") or {}).get("Entity")) if expression else None
        return "aggregation", entity, aggregation.get("Property")
    if field:
        return "unsupported", None, None
    return None, None, None


def _maybe_data_source(model: dict, expression: object, name: str | None) -> None:
    text = _expression_text(expression)
    if not text:
        return
    if "Sql.Database" in text or "Odbc." in text or "Web.Contents" in text:
        model["data_sources"].append({"gateway_id": None, "connection_details": name or "expression-source"})


def _expression_text(value: object) -> str | None:
    if value is None:
        return None
    if isinstance(value, list):
        return "\n".join(str(item) for item in value)
    return str(value)


def _as_int(value: object) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _dataset_id_from_pbir(payload: object) -> str | None:
    if not isinstance(payload, dict):
        return None
    reference = payload.get("datasetReference")
    if not isinstance(reference, dict):
        return None
    by_connection = reference.get("byConnection") if isinstance(reference.get("byConnection"), dict) else {}
    connection = str(by_connection.get("connectionString") or "")
    marker = "semanticmodelid="
    if marker in connection.lower():
        start = connection.lower().index(marker) + len(marker)
        value = connection[start:].split(";")[0].strip()
        return value or None
    by_path = reference.get("byPath") if isinstance(reference.get("byPath"), dict) else {}
    path = by_path.get("path")
    return str(path) if path else None


def _as_float(value: object) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _indent(line: str) -> int:
    count = 0
    for char in line:
        if char == "\t":
            count += 1
        elif char == " ":
            count += 1
        else:
            break
    return count


def _enforce_object_limit(payload: dict) -> None:
    total = 0
    for key, value in payload.items():
        if isinstance(value, list):
            total += len(value)
    if total > MAX_OBJECTS:
        payload["limitations"].append("too_many_objects")
        for key, value in list(payload.items()):
            if isinstance(value, list) and key not in {"unsupported", "limitations"}:
                payload[key] = value[:MAX_OBJECTS]
