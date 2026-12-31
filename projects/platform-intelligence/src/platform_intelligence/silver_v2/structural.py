"""DE-06C structural entity construction from parsed native definitions."""

from __future__ import annotations

import json

from platform_intelligence.silver_v2 import PARSER_VERSION
from platform_intelligence.silver_v2.extract import scanner_result
from platform_intelligence.silver_v2.history import completeness_of, envelope
from platform_intelligence.silver_v2.identity import entity_key, observation_key, structural_object_key, subartifact_key
from platform_intelligence.silver_v2.identity_resolution import record_structural_object
from platform_intelligence.silver_v2.parsers import parse_definition, parse_scanner_model
from platform_intelligence.silver_v2.quality import issue

DE06C_TABLES = [
    "model_calculation_group",
    "model_calculation_item",
    "model_column",
    "model_column_observation",
    "model_column_permission",
    "model_data_source",
    "model_expression",
    "model_hierarchy",
    "model_measure",
    "model_measure_observation",
    "model_partition",
    "model_partition_observation",
    "model_relationship",
    "model_relationship_observation",
    "model_role",
    "model_table",
    "model_table_observation",
    "model_table_permission",
    "parser_outcome",
    "report_bookmark",
    "report_definition_observation",
    "report_filter",
    "report_page",
    "report_page_observation",
    "report_sort",
    "report_visual",
    "report_visual_field_reference",
    "report_visual_observation",
    "semantic_model_definition_observation",
]

RESTRICTED_TABLES = {"model_expression", "model_data_source", "semantic_model_definition_observation"}


def consume_definition(builder, observation: dict, payload: object) -> None:
    source_id = observation.get("source_id")
    resource_id = observation.get("resource_id")
    if not resource_id:
        return
    kind = "Report" if source_id == "fabric.report_definition" else "SemanticModel"
    builder.ensure_artifact(resource_id, kind)
    status = completeness_of(observation)
    parsed = parse_definition(payload, artifact_kind="report" if kind == "Report" else "model", completeness=status)
    lineage_id = builder.lineage_for(observation)
    env = envelope(observation, builder.context.run_id, lineage_id)
    parser_outcome_id = observation_key("parser_outcome", observation["observation_id"], PARSER_VERSION)
    builder.add(
        "parser_outcome",
        {
            "parser_outcome_id": parser_outcome_id,
            "definition_format": parsed.get("definition_format"),
            "parser_status": parsed["parser_status"],
            "parser_version": PARSER_VERSION,
            "unsupported_constructs": json.dumps(sorted(set(parsed.get("unsupported") or []) | set(parsed.get("limitations") or []))),
            **env,
        },
        (parser_outcome_id,),
    )
    builder.completeness(observation, "definition", resource_id, _definition_completeness(status, parsed["parser_status"]))
    if parsed["parser_status"] in {"failed", "partial"}:
        quality = issue(
            builder.context.run_id,
            "parser_outcome",
            "parser_failure" if parsed["parser_status"] == "failed" else "unsupported_construct",
            "warning",
            f"Definition parser status {parsed['parser_status']} for {resource_id}",
            builder.context.tenant_id,
            observation["observation_id"],
            env["evidence_availability_at"],
            lineage_id,
        )
        builder.add("data_quality_issue", quality, (quality["issue_id"],))
    if kind == "Report":
        report_key = entity_key(builder.context.tenant_id, "report", resource_id)
        observation_id = observation_key("report_definition_observation", report_key, observation["observation_id"])
        builder.add(
            "report_definition_observation",
            {
                "report_definition_observation_id": observation_id,
                "report_key": report_key,
                "definition_format": parsed.get("definition_format"),
                "definition_fingerprint": parsed.get("definition_fingerprint"),
                "parser_status": parsed["parser_status"],
                **env,
            },
            (observation_id,),
        )
        if parsed["parser_status"] in {"parsed", "partial"}:
            _write_report(builder, observation, env, report_key, parsed["report"])
            if not hasattr(builder, "definition_bindings"):
                builder.definition_bindings = {}
            if parsed["report"].get("dataset_id"):
                builder.definition_bindings[(report_key, observation["observation_id"])] = {
                    "model_id": parsed["report"].get("dataset_id"),
                    "source_observation_id": observation["observation_id"],
                    "effective_start_at": parsed["report"].get("effective_start_at") or parsed["report"].get("datasetEffectiveStart"),
                    "effective_end_at": parsed["report"].get("effective_end_at") or parsed["report"].get("datasetEffectiveEnd"),
                }
                builder.definition_bindings[report_key] = builder.definition_bindings[(report_key, observation["observation_id"])]
        return
    model_key = entity_key(builder.context.tenant_id, "semantic_model", resource_id)
    observation_id = observation_key("semantic_model_definition_observation", model_key, observation["observation_id"])
    builder.add(
        "semantic_model_definition_observation",
        {
            "model_definition_observation_id": observation_id,
            "model_key": model_key,
            "definition_format": parsed.get("definition_format"),
            "definition_fingerprint": parsed.get("definition_fingerprint"),
            "parser_status": parsed["parser_status"],
            **env,
        },
        (observation_id,),
    )
    if parsed["parser_status"] in {"parsed", "partial"}:
        _write_model(builder, observation, env, model_key, parsed["model"], source_id)


def consume_scanner_structure(builder, observation: dict, payload: object) -> None:
    result = scanner_result(payload)
    if result is None:
        return
    env_base = envelope(observation, builder.context.run_id, builder.lineage_for(observation))
    for workspace in result.get("workspaces") or []:
        for dataset in workspace.get("datasets") or []:
            model_id = dataset.get("id")
            if not model_id:
                continue
            builder.ensure_artifact(model_id, "SemanticModel")
            model_key = entity_key(builder.context.tenant_id, "semantic_model", model_id)
            parsed = parse_scanner_model(dataset)
            _write_model(builder, observation, env_base, model_key, parsed, "powerbi.workspace_scanner")
            for instance in result.get("datasourceInstances") or []:
                if isinstance(instance, dict):
                    data_source_id = observation_key("model_data_source", model_key, observation["observation_id"], str(instance.get("datasourceId") or instance.get("datasourceType") or ""))
                    builder.add(
                        "model_data_source",
                        {
                            "data_source_id": data_source_id,
                            "model_key": model_key,
                            "gateway_id": instance.get("gatewayId"),
                            "connection_details": instance.get("datasourceType") or instance.get("datasourceId"),
                            **env_base,
                        },
                        (data_source_id,),
                    )


def _definition_completeness(acquisition: str, parser_status: str) -> str:
    if acquisition == "unauthorized":
        return "unauthorized"
    if parser_status == "incomplete":
        return "missing"
    if parser_status == "unsupported":
        return "unsupported"
    if parser_status == "failed":
        return "parse_failure"
    if parser_status == "partial":
        return "partial"
    if parser_status == "parsed":
        return "complete"
    return acquisition


def _write_report(builder, observation: dict, env: dict, report_key: str, report: dict) -> None:
    page_keys = {}
    visual_keys = {}
    for page in report.get("pages") or []:
        page_name = page.get("page_name")
        if not page_name:
            continue
        page_key = subartifact_key(report_key, "report_page", page_name)
        page_keys[page_name] = page_key
        builder.add("report_page", {"page_key": page_key, "report_key": report_key, "page_name": page_name}, (page_key,))
        observation_id = observation_key("report_page_observation", page_key, observation["observation_id"])
        builder.add(
            "report_page_observation",
            {
                "page_observation_id": observation_id,
                "page_key": page_key,
                "page_display_name": page.get("display_name"),
                "page_order": page.get("page_order"),
                "visibility_state": page.get("visibility_state"),
                "page_width": page.get("page_width"),
                "page_height": page.get("page_height"),
                **env,
            },
            (observation_id,),
        )
        builder.completeness(observation, "page", page_key, env["completeness_status"])
    for visual in report.get("visuals") or []:
        page_key = page_keys.get(visual.get("page_name"))
        visual_name = visual.get("visual_name")
        if not page_key or not visual_name:
            continue
        visual_key = subartifact_key(page_key, "report_visual", visual_name)
        visual_keys[(visual.get("page_name"), visual_name)] = visual_key
        builder.add("report_visual", {"visual_key": visual_key, "page_key": page_key, "visual_name": visual_name}, (visual_key,))
        observation_id = observation_key("report_visual_observation", visual_key, observation["observation_id"])
        builder.add(
            "report_visual_observation",
            {
                "visual_observation_id": observation_id,
                "visual_key": visual_key,
                "visual_type": visual.get("visual_type"),
                "position_x": visual.get("position_x"),
                "position_y": visual.get("position_y"),
                "visual_width": visual.get("visual_width"),
                "visual_height": visual.get("visual_height"),
                **env,
            },
            (observation_id,),
        )
    for filt in report.get("filters") or []:
        owner_key = report_key
        if filt.get("filter_scope") == "page":
            owner_key = page_keys.get(filt.get("owner")) or report_key
        elif filt.get("filter_scope") == "visual":
            owner = filt.get("owner") or ""
            page_name, _, visual_name = owner.partition("/")
            owner_key = visual_keys.get((page_name, visual_name)) or report_key
        filter_id = observation_key("report_filter", owner_key, str(filt.get("filter_name") or ""), observation["observation_id"], filt.get("filter_scope") or "")
        builder.add(
            "report_filter",
            {
                "filter_id": filter_id,
                "owner_object_key": owner_key,
                "filter_name": filt.get("filter_name"),
                "filter_scope": filt.get("filter_scope") or "report",
                **env,
            },
            (filter_id,),
        )
    for sort in report.get("sorts") or []:
        visual_key = visual_keys.get((sort.get("page_name"), sort.get("visual_name")))
        if not visual_key:
            continue
        sort_id = observation_key("report_sort", visual_key, observation["observation_id"], str(sort.get("sort_direction") or ""))
        builder.add(
            "report_sort",
            {"sort_id": sort_id, "visual_key": visual_key, "sort_direction": sort.get("sort_direction"), **env},
            (sort_id,),
        )
    for bookmark in report.get("bookmarks") or []:
        bookmark_id = observation_key("report_bookmark", report_key, str(bookmark.get("name") or ""), observation["observation_id"])
        builder.add(
            "report_bookmark",
            {
                "bookmark_id": bookmark_id,
                "report_key": report_key,
                "bookmark_name": bookmark.get("name"),
                "acquisition_status": bookmark.get("acquisition_status") or "acquired",
                **env,
            },
            (bookmark_id,),
        )
    for reference in report.get("field_references") or []:
        visual_key = visual_keys.get((reference.get("page_name"), reference.get("visual_name")))
        if not visual_key:
            continue
        field_reference_id = observation_key(
            "report_visual_field_reference",
            visual_key,
            str(reference.get("query_ref") or ""),
            observation["observation_id"],
            str(reference.get("referenced_property_name") or ""),
        )
        builder.add(
            "report_visual_field_reference",
            {
                "field_reference_id": field_reference_id,
                "visual_key": visual_key,
                "query_ref": reference.get("query_ref"),
                "referenced_entity_name": reference.get("referenced_entity_name"),
                "referenced_property_name": reference.get("referenced_property_name"),
                "reference_kind": reference.get("reference_kind"),
                "resolution_status": reference.get("resolution_status") or "unresolved",
                "resolved_object_key": None,
                **env,
            },
            (field_reference_id,),
        )


def _write_model(builder, observation: dict, env: dict, model_key: str, model: dict, source_id: str) -> None:
    table_keys = {}
    column_keys = {}
    measure_keys = {}
    partition_keys = {}
    group_keys = {}
    role_ids = {}
    for table in model.get("tables") or []:
        table_name = table.get("table_name")
        if not table_name:
            continue
        table_key = structural_object_key(model_key, "model_table", table_name, table.get("lineage_tag"))
        table_keys[table_name] = table_key
        record_structural_object(builder, observation, kind="table", model_key=model_key, table_name=table_name, object_name=table_name, object_key=table_key, parent_key=model_key, lineage_tag=table.get("lineage_tag"))
        builder.add("model_table", {"table_key": table_key, "model_key": model_key, "table_name": table_name}, (table_key,))
        observation_id = observation_key("model_table_observation", table_key, observation["observation_id"], source_id)
        builder.add(
            "model_table_observation",
            {
                "table_observation_id": observation_id,
                "table_key": table_key,
                "table_description": table.get("description"),
                "is_hidden": table.get("is_hidden"),
                "source_id": source_id,
                **env,
            },
            (observation_id,),
        )
    for column in model.get("columns") or []:
        table_key = table_keys.get(column.get("table_name"))
        column_name = column.get("column_name")
        if not table_key or not column_name:
            continue
        column_key = structural_object_key(table_key, "model_column", column_name, column.get("lineage_tag"))
        column_keys[(column.get("table_name"), column_name)] = column_key
        record_structural_object(builder, observation, kind="column", model_key=model_key, table_name=column.get("table_name"), object_name=column_name, object_key=column_key, parent_key=table_key, lineage_tag=column.get("lineage_tag"))
        builder.add("model_column", {"column_key": column_key, "table_key": table_key, "column_name": column_name}, (column_key,))
        observation_id = observation_key("model_column_observation", column_key, observation["observation_id"], source_id)
        builder.add(
            "model_column_observation",
            {
                "column_observation_id": observation_id,
                "column_key": column_key,
                "data_type": column.get("data_type"),
                "is_hidden": column.get("is_hidden"),
                "format_string": column.get("format_string"),
                "source_column": column.get("source_column"),
                "is_calculated": column.get("is_calculated"),
                **env,
            },
            (observation_id,),
        )
        if column.get("expression_text"):
            _write_expression(builder, env, column_key, "dax_calculated_column", column.get("expression_text"))
    for measure in model.get("measures") or []:
        table_key = table_keys.get(measure.get("table_name"))
        measure_name = measure.get("measure_name")
        if not table_key or not measure_name:
            continue
        measure_key = structural_object_key(table_key, "model_measure", measure_name, measure.get("lineage_tag"))
        measure_keys[(measure.get("table_name"), measure_name)] = measure_key
        record_structural_object(builder, observation, kind="measure", model_key=model_key, table_name=measure.get("table_name"), object_name=measure_name, object_key=measure_key, parent_key=table_key, lineage_tag=measure.get("lineage_tag"))
        builder.add("model_measure", {"measure_key": measure_key, "table_key": table_key, "measure_name": measure_name}, (measure_key,))
        observation_id = observation_key("model_measure_observation", measure_key, observation["observation_id"], source_id)
        builder.add(
            "model_measure_observation",
            {
                "measure_observation_id": observation_id,
                "measure_key": measure_key,
                "measure_description": measure.get("description"),
                "display_folder": measure.get("display_folder"),
                "format_string": measure.get("format_string"),
                "is_hidden": measure.get("is_hidden"),
                "has_expression": bool(measure.get("expression_text")),
                **env,
            },
            (observation_id,),
        )
        if measure.get("expression_text"):
            _write_expression(builder, env, measure_key, "dax_measure", measure.get("expression_text"))
    for partition in model.get("partitions") or []:
        table_key = table_keys.get(partition.get("table_name"))
        partition_name = partition.get("partition_name")
        if not table_key or not partition_name:
            continue
        partition_key = subartifact_key(table_key, "model_partition", partition_name)
        partition_keys[(partition.get("table_name"), partition_name)] = partition_key
        builder.add("model_partition", {"partition_key": partition_key, "table_key": table_key, "partition_name": partition_name}, (partition_key,))
        observation_id = observation_key("model_partition_observation", partition_key, observation["observation_id"], source_id)
        builder.add(
            "model_partition_observation",
            {
                "partition_observation_id": observation_id,
                "partition_key": partition_key,
                "partition_mode": partition.get("partition_mode"),
                "has_expression": bool(partition.get("expression_text")),
                **env,
            },
            (observation_id,),
        )
        if partition.get("expression_text"):
            _write_expression(builder, env, partition_key, partition.get("expression_kind") or "partition_m", partition.get("expression_text"))
    for relationship in model.get("relationships") or []:
        name = relationship.get("relationship_name")
        if not name:
            continue
        relationship_key = subartifact_key(model_key, "model_relationship", name)
        builder.add(
            "model_relationship",
            {
                "model_relationship_key": relationship_key,
                "model_key": model_key,
                "relationship_name": name,
                **env,
            },
            (relationship_key,),
        )
        from_key = column_keys.get((relationship.get("from_table"), relationship.get("from_column")))
        to_key = column_keys.get((relationship.get("to_table"), relationship.get("to_column")))
        observation_id = observation_key("model_relationship_observation", relationship_key, observation["observation_id"], source_id)
        builder.add(
            "model_relationship_observation",
            {
                "model_relationship_observation_id": observation_id,
                "model_relationship_key": relationship_key,
                "from_column_key": from_key,
                "to_column_key": to_key,
                "from_cardinality": relationship.get("from_cardinality"),
                "to_cardinality": relationship.get("to_cardinality"),
                "cross_filter_behavior": relationship.get("cross_filter_behavior"),
                "is_active": relationship.get("is_active"),
                **env,
            },
            (observation_id,),
        )
        if relationship.get("from_column") and from_key is None:
            builder.completeness(observation, "relationship", relationship_key, "unresolved_reference")
    for hierarchy in model.get("hierarchies") or []:
        table_key = table_keys.get(hierarchy.get("table_name"))
        if not table_key or not hierarchy.get("hierarchy_name"):
            continue
        hierarchy_id = observation_key("model_hierarchy", table_key, hierarchy["hierarchy_name"], observation["observation_id"], source_id)
        builder.add(
            "model_hierarchy",
            {"hierarchy_id": hierarchy_id, "table_key": table_key, "hierarchy_name": hierarchy["hierarchy_name"], **env},
            (hierarchy_id,),
        )
    for group in model.get("calculation_groups") or []:
        name = group.get("calculation_group_name")
        if not name:
            continue
        group_key = subartifact_key(model_key, "model_calculation_group", name)
        group_keys[name] = group_key
        builder.add(
            "model_calculation_group",
            {"calculation_group_key": group_key, "model_key": model_key, "calculation_group_name": name},
            (group_key,),
        )
    for item in model.get("calculation_items") or []:
        group_key = group_keys.get(item.get("calculation_group_name"))
        if not group_key or not item.get("calculation_item_name"):
            continue
        item_id = observation_key("model_calculation_item", group_key, item["calculation_item_name"], observation["observation_id"], source_id)
        builder.add(
            "model_calculation_item",
            {
                "calculation_item_id": item_id,
                "calculation_group_key": group_key,
                "calculation_item_name": item["calculation_item_name"],
                "precedence": item.get("precedence"),
                "has_expression": bool(item.get("expression_text")),
                **env,
            },
            (item_id,),
        )
        if item.get("expression_text"):
            _write_expression(builder, env, item_id, "dax_calculation_item", item.get("expression_text"))
        if item.get("format_expression"):
            _write_expression(builder, env, item_id, "dax_format", item.get("format_expression"))
    for role in model.get("roles") or []:
        role_name = role.get("role_name")
        if not role_name:
            continue
        role_id = observation_key("model_role", model_key, role_name, observation["observation_id"], source_id)
        role_ids[role_name] = role_id
        builder.add(
            "model_role",
            {
                "role_id": role_id,
                "model_key": model_key,
                "role_name": role_name,
                "model_permission": role.get("model_permission"),
                **env,
            },
            (role_id,),
        )
    for permission in model.get("table_permissions") or []:
        role_id = role_ids.get(permission.get("role_name"))
        if not role_id or not permission.get("table_name"):
            continue
        permission_id = observation_key("model_table_permission", role_id, permission["table_name"], observation["observation_id"])
        builder.add(
            "model_table_permission",
            {
                "table_permission_id": permission_id,
                "role_id": role_id,
                "table_name": permission["table_name"],
                "has_filter_expression": bool(permission.get("filter_expression")),
                **env,
            },
            (permission_id,),
        )
        if permission.get("filter_expression"):
            _write_expression(builder, env, permission_id, "role_filter", permission.get("filter_expression"))
    for permission in model.get("column_permissions") or []:
        role_id = role_ids.get(permission.get("role_name"))
        if not role_id:
            continue
        permission_id = observation_key(
            "model_column_permission",
            role_id,
            str(permission.get("table_name") or ""),
            str(permission.get("column_name") or ""),
            observation["observation_id"],
        )
        builder.add(
            "model_column_permission",
            {
                "column_permission_id": permission_id,
                "role_id": role_id,
                "table_name": permission.get("table_name"),
                "column_name": permission.get("column_name"),
                "metadata_permission": permission.get("metadata_permission"),
                **env,
            },
            (permission_id,),
        )
    for expression in model.get("expressions") or []:
        owner = expression.get("owner_name") or model_key
        owner_key = subartifact_key(model_key, "model_expression_owner", str(owner))
        if not hasattr(builder, "shared_expression_names"):
            builder.shared_expression_names = {}
        if expression.get("owner_kind") == "shared" and expression.get("owner_name"):
            builder.shared_expression_names.setdefault(model_key, set()).add(expression.get("owner_name"))
            if not hasattr(builder, "shared_expression_owners"):
                builder.shared_expression_owners = {}
            builder.shared_expression_owners[owner_key] = model_key
        _write_expression(builder, env, owner_key, expression.get("expression_kind") or "shared_m", expression.get("expression_text"))
    for source in model.get("data_sources") or []:
        data_source_id = observation_key("model_data_source", model_key, observation["observation_id"], str(source.get("connection_details") or ""), source_id)
        builder.add(
            "model_data_source",
            {
                "data_source_id": data_source_id,
                "model_key": model_key,
                "gateway_id": source.get("gateway_id"),
                "connection_details": source.get("connection_details"),
                **env,
            },
            (data_source_id,),
        )


def _write_expression(builder, env: dict, owner_object_key: str, expression_kind: str, expression_text: str | None) -> None:
    if not expression_text:
        return
    expression_id = observation_key("model_expression", owner_object_key, expression_kind, env["source_observation_id"])
    builder.add(
        "model_expression",
        {
            "expression_id": expression_id,
            "owner_object_key": owner_object_key,
            "expression_kind": expression_kind,
            "expression_text": expression_text,
            "expression_availability": "acquired",
            **env,
        },
        (expression_id,),
    )
