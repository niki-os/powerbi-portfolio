"""DE-06D relationship, binding, dependency, conflict, and unresolved-reference construction."""

from __future__ import annotations

from platform_intelligence.silver_v2.dax_refs import extract_dax_references, extract_m_shared_references
from platform_intelligence.silver_v2.extract import scanner_result
from platform_intelligence.silver_v2.history import envelope
from platform_intelligence.silver_v2.identity import entity_key, observation_key
from platform_intelligence.silver_v2.identity_resolution import source_time
from platform_intelligence.silver_v2.quality import issue

DE06D_TABLES = [
    "expression_dependency",
    "relationship_edge",
    "report_model_binding",
    "source_conflict",
    "unresolved_reference",
    "workspace_capacity_assignment",
]

DAX_KINDS = {
    "dax_measure",
    "dax_calculated_column",
    "dax_calculation_item",
    "calculated_table",
    "partition_calculated",
}
M_KINDS = {"partition_m", "shared_m", "scanner_table_source"}


def apply_lineage(builder) -> None:
    indexes = _indexes(builder)
    _capacity_assignments(builder, indexes)
    _bindings(builder, indexes)
    _resolve_fields(builder, indexes)
    _expression_dependencies(builder, indexes)
    _relationship_edges(builder, indexes)
    _scanner_upstream(builder, indexes)
    _source_conflicts(builder, indexes)
    _unresolved_identity(builder)
    _relationship_completeness(builder)


def _indexes(builder) -> dict:
    tables = builder.tables
    reports = {row["report_key"]: row for row in tables["report"]}
    models = {row["model_key"]: row for row in tables["semantic_model"]}
    models_by_id = {}
    for row in tables["semantic_model"]:
        models_by_id.setdefault(row["model_id"], []).append(row)
    workspaces = {row["workspace_key"]: row for row in tables["workspace"]}
    workspace_by_id = {row["workspace_id"]: row for row in tables["workspace"]}
    model_workspace = {}
    for row in tables["semantic_model_observation"]:
        if row.get("workspace_key"):
            model_workspace.setdefault(row["model_key"], row["workspace_key"])
    report_workspace = {}
    for row in tables["report_observation"]:
        if row.get("workspace_key"):
            report_workspace.setdefault(row["report_key"], row["workspace_key"])
    model_tables = {}
    for row in tables["model_table"]:
        model_tables.setdefault(row["model_key"], {})[row["table_name"]] = row
    columns = {}
    measures = {}
    for row in tables["model_column"]:
        table = next((item for item in tables["model_table"] if item["table_key"] == row["table_key"]), None)
        if table:
            columns[(table["model_key"], table["table_name"], row["column_name"])] = row
    for row in tables["model_measure"]:
        table = next((item for item in tables["model_table"] if item["table_key"] == row["table_key"]), None)
        if table:
            measures[(table["model_key"], table["table_name"], row["measure_name"])] = row
            measures.setdefault(("unqualified", table["model_key"], row["measure_name"]), []).append(row)
    visuals = {row["visual_key"]: row for row in tables["report_visual"]}
    pages = {row["page_key"]: row for row in tables["report_page"]}
    capacities = {row["capacity_id"]: row for row in tables["capacity"]}
    return {
        "reports": reports,
        "models": models,
        "models_by_id": models_by_id,
        "workspaces": workspaces,
        "workspace_by_id": workspace_by_id,
        "model_workspace": model_workspace,
        "report_workspace": report_workspace,
        "model_tables": model_tables,
        "columns": columns,
        "measures": measures,
        "visuals": visuals,
        "pages": pages,
        "capacities": capacities,
    }


def _env_from_row(builder, row: dict) -> dict:
    observation = builder.observation_by_id.get(row.get("source_observation_id"))
    if observation:
        return envelope(observation, builder.context.run_id, builder.lineage_for(observation))
    return {
        "tenant_id": row.get("tenant_id") or builder.context.tenant_id,
        "source_observation_id": row.get("source_observation_id"),
        "evidence_availability_at": row.get("evidence_availability_at"),
        "acquired_at": row.get("acquired_at"),
        "completeness_status": row.get("completeness_status") or "unknown",
        "lineage_id": row.get("lineage_id"),
        "transformation_run_id": builder.context.run_id,
    }


def _capacity_assignments(builder, indexes: dict) -> None:
    for row in builder.tables["workspace_observation"]:
        env = _env_from_row(builder, row)
        capacity_id = row.get("capacity_id")
        resolved = bool(capacity_id) and capacity_id in indexes["capacities"]
        assignment_id = observation_key("workspace_capacity_assignment", row["workspace_key"], capacity_id or "", row["source_observation_id"], row.get("source_id") or "")
        builder.add(
            "workspace_capacity_assignment",
            {
                "assignment_id": assignment_id,
                "workspace_key": row["workspace_key"],
                "capacity_id": capacity_id,
                "resolution_status": "resolved" if resolved else "unresolved",
                **env,
            },
            (assignment_id,),
        )
        if capacity_id and not resolved:
            _unresolved(builder, env, row["workspace_key"], capacity_id, "capacity_reference")


def _bindings(builder, indexes: dict) -> None:
    definition_refs = getattr(builder, "definition_bindings", {})
    for row in builder.tables["report_observation"]:
        env = _env_from_row(builder, row)
        report_key = row["report_key"]
        report_workspace_key = row.get("workspace_key") or indexes["report_workspace"].get(report_key)
        report_workspace_id = (indexes["workspaces"].get(report_workspace_key) or {}).get("workspace_id")
        scanner_model_id = row.get("dataset_id") or None
        scanner_workspace_id = row.get("dataset_workspace_id") or None
        status, model_key, model_workspace_id, reason = _resolve_model(builder, indexes, scanner_model_id, scanner_workspace_id, report_workspace_id, row.get("evidence_availability_at"), source_time(builder.observation_by_id.get(row["source_observation_id"])))
        is_cross = None
        if report_workspace_id and model_workspace_id:
            is_cross = report_workspace_id != model_workspace_id
        elif scanner_workspace_id and report_workspace_id:
            is_cross = scanner_workspace_id != report_workspace_id
        binding_id = observation_key("report_model_binding", report_key, scanner_model_id or "", row["source_observation_id"], "scanner")
        builder.add(
            "report_model_binding",
            {
                "binding_id": binding_id,
                "report_key": report_key,
                "report_workspace_id": report_workspace_id,
                "model_id": scanner_model_id,
                "model_workspace_id": model_workspace_id or scanner_workspace_id,
                "binding_evidence_type": "scanner",
                "resolution_status": status,
                "is_cross_workspace": is_cross,
                "effective_start_at": (getattr(builder, "binding_effective", {}).get((report_key, row["source_observation_id"])) or {}).get("effective_start_at"),
                "effective_end_at": (getattr(builder, "binding_effective", {}).get((report_key, row["source_observation_id"])) or {}).get("effective_end_at"),
                **env,
            },
            (binding_id,),
        )
        if status != "resolved":
            _unresolved(builder, env, report_key, scanner_model_id or "missing-model-id", reason or "unresolved_binding")
    for key, definition in definition_refs.items():
        if not isinstance(key, tuple):
            continue
        report_key, observation_id = key
        observation = builder.observation_by_id.get(observation_id)
        if not observation:
            continue
        env = envelope(observation, builder.context.run_id, builder.lineage_for(observation))
        report_workspace_key = indexes["report_workspace"].get(report_key)
        report_workspace_id = (indexes["workspaces"].get(report_workspace_key) or {}).get("workspace_id")
        model_id = definition.get("model_id")
        status, model_key, model_workspace_id, reason = _resolve_model(builder, indexes, model_id, None, report_workspace_id, env.get("evidence_availability_at"), source_time(observation))
        is_cross = report_workspace_id != model_workspace_id if report_workspace_id and model_workspace_id else None
        binding_id = observation_key("report_model_binding", report_key, model_id or "", observation_id, "definition")
        builder.add(
            "report_model_binding",
            {
                "binding_id": binding_id,
                "report_key": report_key,
                "report_workspace_id": report_workspace_id,
                "model_id": model_id,
                "model_workspace_id": model_workspace_id,
                "binding_evidence_type": "definition",
                "resolution_status": status,
                "is_cross_workspace": is_cross,
                "effective_start_at": definition.get("effective_start_at"),
                "effective_end_at": definition.get("effective_end_at"),
                **env,
            },
            (binding_id,),
        )
        if status != "resolved":
            _unresolved(builder, env, report_key, model_id or "missing-model-id", reason or "unresolved_binding")
        scanner_ids = {
            row.get("dataset_id")
            for row in builder.tables["report_observation"]
            if row["report_key"] == report_key and row.get("dataset_id")
        }
        if model_id and scanner_ids and model_id not in scanner_ids:
            _conflict(builder, env, report_key, "report.dataset_id", model_id, "selected")


def _resolve_model(builder, indexes: dict, model_id: str | None, model_workspace_id: str | None, report_workspace_id: str | None, available: str | None = None, observed: str | None = None) -> tuple[str, str | None, str | None, str | None]:
    if not model_id:
        return "unresolved", None, model_workspace_id, "missing_native_identifier"
    eligible_keys = {
        row["model_key"]
        for row in builder.tables["semantic_model_observation"] + builder.tables["semantic_model_definition_observation"]
        if _eligible(builder, row, available, observed)
    }
    candidates = [row for row in (indexes["models_by_id"].get(model_id) or []) if row["model_key"] in eligible_keys]
    if not candidates:
        known = indexes["models_by_id"].get(model_id) or []
        return "unresolved", None, model_workspace_id, "missing_historical_target_observation" if known else "target_not_acquired"
    if len(candidates) > 1:
        return "unresolved", None, model_workspace_id, "ambiguous_target"
    model = candidates[0]
    workspace_key = indexes["model_workspace"].get(model["model_key"])
    resolved_workspace_id = (indexes["workspaces"].get(workspace_key) or {}).get("workspace_id")
    if model_workspace_id and resolved_workspace_id and model_workspace_id != resolved_workspace_id:
        return "unresolved", model["model_key"], resolved_workspace_id, "conflicting_target_evidence"
    return "resolved", model["model_key"], resolved_workspace_id or model_workspace_id, None


def _eligible(builder, row: dict, available: str | None, observed: str | None) -> bool:
    if available and row.get("evidence_availability_at") and str(row["evidence_availability_at"]) > str(available):
        return False
    row_time = source_time(builder.observation_by_id.get(row.get("source_observation_id"))) or row.get("evidence_availability_at")
    if observed and row_time and str(row_time) > str(observed):
        return False
    return True


def _latest_binding(builder, report_key: str, available: str | None, observed: str | None = None) -> dict | None:
    rows = [row for row in builder.tables["report_model_binding"] if row["report_key"] == report_key and _eligible(builder, row, available, observed)]
    if not rows:
        return None
    preferred = [row for row in rows if row.get("binding_evidence_type") == "definition"]
    chosen_pool = preferred or rows
    chosen_pool.sort(key=lambda row: (
        str(source_time(builder.observation_by_id.get(row.get("source_observation_id"))) or row.get("evidence_availability_at") or ""),
        row.get("source_observation_id") or "",
    ))
    return chosen_pool[-1]


def _historical_objects(builder, model_key: str, available: str | None, observed: str | None) -> dict:
    snapshots = [
        item
        for item in getattr(builder, "model_object_snapshots", [])
        if item.get("model_key") == model_key and _eligible(builder, item, available, observed)
    ]
    measures = {}
    columns = {}
    if not snapshots:
        return {"measures": measures, "columns": columns}
    definition_ids = {
        item["source_observation_id"]
        for item in snapshots
        if (builder.observation_by_id.get(item["source_observation_id"]) or {}).get("source_id") == "fabric.semantic_model_definition"
        and item.get("completeness_status") not in {"failed", "unauthorized", "incomplete"}
    }
    selected_ids = definition_ids or {item["source_observation_id"] for item in snapshots}
    latest_stamp = None
    for observation_id in selected_ids:
        stamp = str(source_time(builder.observation_by_id.get(observation_id)) or "")
        if latest_stamp is None or stamp >= latest_stamp:
            latest_stamp = stamp
    cohort = {
        observation_id
        for observation_id in selected_ids
        if str(source_time(builder.observation_by_id.get(observation_id)) or "") == str(latest_stamp or "")
    }
    for item in snapshots:
        if item["source_observation_id"] not in cohort:
            continue
        if item["kind"] == "measure":
            measures[(item["table_name"], item["object_name"])] = {"measure_key": item["object_key"]}
        elif item["kind"] == "column":
            columns[(item["table_name"], item["object_name"])] = {"column_key": item["object_key"]}
    return {"measures": measures, "columns": columns}


def _resolve_fields(builder, indexes: dict) -> None:
    for row in builder.tables["report_visual_field_reference"]:
        visual = indexes["visuals"].get(row["visual_key"])
        page = indexes["pages"].get((visual or {}).get("page_key"))
        report_key = (page or {}).get("report_key")
        env = _env_from_row(builder, row)
        if not report_key:
            row["resolution_status"] = "unresolved"
            _unresolved(builder, env, row["visual_key"], row.get("query_ref") or "missing-parent", "missing_parent_identity")
            continue
        observed = source_time(builder.observation_by_id.get(row.get("source_observation_id"))) or row.get("evidence_availability_at")
        binding = _latest_binding(builder, report_key, row.get("evidence_availability_at"), observed)
        if not binding or binding.get("resolution_status") != "resolved" or not binding.get("model_id"):
            row["resolution_status"] = "incomplete_target_metadata" if binding else "unresolved"
            _unresolved(builder, env, row["visual_key"], row.get("query_ref") or "", "incomplete_target_metadata" if binding else "unresolved_binding")
            continue
        models = indexes["models_by_id"].get(binding["model_id"]) or []
        if len(models) != 1:
            row["resolution_status"] = "ambiguous"
            _unresolved(builder, env, row["visual_key"], row.get("query_ref") or "", "ambiguous_target")
            continue
        model_key = models[0]["model_key"]
        table_name = row.get("referenced_entity_name")
        property_name = row.get("referenced_property_name")
        kind = (row.get("reference_kind") or "").lower()
        target = None
        status = "unresolved"
        historical = _historical_objects(builder, model_key, row.get("evidence_availability_at"), observed)
        if table_name and property_name:
            if historical["measures"] or historical["columns"]:
                measure = historical["measures"].get((table_name, property_name))
                column = historical["columns"].get((table_name, property_name))
            else:
                measure = indexes["measures"].get((model_key, table_name, property_name))
                column = indexes["columns"].get((model_key, table_name, property_name))
            if kind == "measure":
                if measure and column:
                    status = "ambiguous"
                elif measure:
                    target = measure["measure_key"]
                    status = "resolved"
                else:
                    status = "unresolved"
            elif kind in {"column", "aggregation", "aggregated_column"}:
                if column:
                    target = column["column_key"]
                    status = "resolved"
                else:
                    status = "unresolved"
            else:
                if measure and column:
                    status = "ambiguous"
                elif measure:
                    target = measure["measure_key"]
                    status = "resolved"
                elif column:
                    target = column["column_key"]
                    status = "resolved"
        row["resolution_status"] = status
        row["resolved_object_key"] = target
        if status != "resolved":
            _unresolved(builder, env, row["visual_key"], row.get("query_ref") or f"{table_name}.{property_name}", status)


def _owner_model(builder, indexes: dict, owner_key: str) -> str | None:
    for measure in builder.tables["model_measure"]:
        if measure["measure_key"] == owner_key:
            table = next((row for row in builder.tables["model_table"] if row["table_key"] == measure["table_key"]), None)
            return None if table is None else table["model_key"]
    for column in builder.tables["model_column"]:
        if column["column_key"] == owner_key:
            table = next((row for row in builder.tables["model_table"] if row["table_key"] == column["table_key"]), None)
            return None if table is None else table["model_key"]
    for partition in builder.tables["model_partition"]:
        if partition["partition_key"] == owner_key:
            table = next((row for row in builder.tables["model_table"] if row["table_key"] == partition["table_key"]), None)
            return None if table is None else table["model_key"]
    for item in builder.tables["model_calculation_item"]:
        if item.get("calculation_item_id") == owner_key or item.get("calculation_item_key") == owner_key:
            group = next((row for row in builder.tables["model_calculation_group"] if row["calculation_group_key"] == item.get("calculation_group_key")), None)
            return None if group is None else group.get("model_key")
    if owner_key in indexes["models"]:
        return owner_key
    owners = getattr(builder, "shared_expression_owners", {})
    if owner_key in owners:
        return owners[owner_key]
    return None


def _expression_dependencies(builder, indexes: dict) -> None:
    shared_by_model: dict[str, set[str]] = {}
    shared_keys: dict[tuple[str, str], str] = {}
    for expression in builder.tables["model_expression"]:
        if expression.get("expression_kind") == "shared_m":
            model_key = expression.get("owner_object_key")
            # shared expressions are stored against model or generated owner keys; recover names from restricted text only through known expression rows
            shared_by_model.setdefault(model_key, set())
    # Shared expression names are recovered from partition/source references after scanning owner keys that belong to models.
    for expression in builder.tables["model_expression"]:
        owner = expression.get("owner_object_key")
        model_key = _owner_model(builder, indexes, owner) or (owner if owner in indexes["models"] else None)
        if expression.get("expression_kind") == "shared_m" and model_key:
            # owner_name is not stored; use a stable placeholder from expression_id only when a matching partition reference exists later
            shared_keys[(model_key, expression["expression_id"])] = expression["expression_id"]
    known_shared_names = getattr(builder, "shared_expression_names", {}) or _shared_expression_names(builder)
    for model_key, names in known_shared_names.items():
        shared_by_model[model_key] = set(names)
    for expression in builder.tables["model_expression"]:
        env = _env_from_row(builder, expression)
        owner = expression["owner_object_key"]
        model_key = _owner_model(builder, indexes, owner)
        kind = expression.get("expression_kind") or ""
        text = expression.get("expression_text")
        if kind == "dax_format":
            dependency_id = observation_key("expression_dependency", owner, "", expression["source_observation_id"], "unsupported_format")
            builder.add(
                "expression_dependency",
                {
                    "dependency_id": dependency_id,
                    "owner_object_key": owner,
                    "target_reference": None,
                    "dependency_kind": "unresolved",
                    "parser_status": "unsupported",
                    **env,
                },
                (dependency_id,),
            )
            continue
        if kind in DAX_KINDS or kind.startswith("dax_"):
            parsed = extract_dax_references(text)
            if not parsed["references"]:
                dependency_id = observation_key("expression_dependency", owner, "", expression["source_observation_id"], parsed["parser_status"])
                builder.add(
                    "expression_dependency",
                    {
                        "dependency_id": dependency_id,
                        "owner_object_key": owner,
                        "target_reference": None,
                        "dependency_kind": "dynamic" if parsed.get("dynamic") else "unresolved",
                        "parser_status": parsed["parser_status"],
                        **env,
                    },
                    (dependency_id,),
                )
            for reference in parsed["references"]:
                target_key, status = _resolve_dax_reference(indexes, model_key, owner, reference)
                dependency_id = observation_key("expression_dependency", owner, reference["reference"], expression["source_observation_id"])
                builder.add(
                    "expression_dependency",
                    {
                        "dependency_id": dependency_id,
                        "owner_object_key": owner,
                        "target_reference": reference["reference"],
                        "dependency_kind": "parsed" if status == "resolved" else ("dynamic" if parsed.get("dynamic") else "unresolved"),
                        "parser_status": parsed["parser_status"] if status == "resolved" else status,
                        **env,
                    },
                    (dependency_id,),
                )
                if status != "resolved":
                    _unresolved(builder, env, owner, reference["reference"], status)
            continue
        if kind in M_KINDS:
            parsed = extract_m_shared_references(text, shared_by_model.get(model_key) or set())
            if not parsed["references"]:
                dependency_id = observation_key("expression_dependency", owner, "", expression["source_observation_id"], "unsupported_m")
                builder.add(
                    "expression_dependency",
                    {
                        "dependency_id": dependency_id,
                        "owner_object_key": owner,
                        "target_reference": None,
                        "dependency_kind": "unresolved",
                        "parser_status": "unsupported",
                        **env,
                    },
                    (dependency_id,),
                )
            for reference in parsed["references"]:
                dependency_id = observation_key("expression_dependency", owner, reference["reference"], expression["source_observation_id"])
                builder.add(
                    "expression_dependency",
                    {
                        "dependency_id": dependency_id,
                        "owner_object_key": owner,
                        "target_reference": reference["reference"],
                        "dependency_kind": "explicit",
                        "parser_status": parsed["parser_status"],
                        **env,
                    },
                    (dependency_id,),
                )
            continue
        dependency_id = observation_key("expression_dependency", owner, "", expression["source_observation_id"], "unsupported")
        builder.add(
            "expression_dependency",
            {
                "dependency_id": dependency_id,
                "owner_object_key": owner,
                "target_reference": None,
                "dependency_kind": "unresolved",
                "parser_status": "unsupported",
                **env,
            },
            (dependency_id,),
        )


def _shared_expression_names(builder) -> dict[str, set[str]]:
    names: dict[str, set[str]] = {}
    for item in builder.selected:
        payload = item.get("payload")
        observation = item["observation"]
        if observation.get("source_id") != "fabric.semantic_model_definition":
            continue
        model_id = observation.get("resource_id")
        if not model_id:
            continue
        model_key = entity_key(builder.context.tenant_id, "semantic_model", model_id)
        definition = payload.get("definition") if isinstance(payload, dict) else None
        parts = (definition or {}).get("parts") if isinstance(definition, dict) else None
        if not isinstance(parts, list):
            continue
        import base64

        for part in parts:
            path = str(part.get("path") or "")
            raw = part.get("payload")
            if not isinstance(raw, str):
                continue
            try:
                text = base64.b64decode(raw).decode("utf-8")
            except Exception:
                continue
            if path.endswith("expressions.tmdl") or path.endswith("model.bim"):
                for line in text.splitlines():
                    stripped = line.strip()
                    if stripped.startswith("expression "):
                        name = stripped.split("=", 1)[0].replace("expression ", "").strip().strip("'")
                        if name:
                            names.setdefault(model_key, set()).add(name)
            if '"expressions"' in text and "model.bim" in path:
                pass
    return names


def _resolve_dax_reference(indexes: dict, model_key: str | None, owner_key: str, reference: dict) -> tuple[str | None, str]:
    if not model_key:
        return None, "unresolved"
    if reference["kind"] == "qualified":
        measure = indexes["measures"].get((model_key, reference["table_name"], reference["object_name"]))
        column = indexes["columns"].get((model_key, reference["table_name"], reference["object_name"]))
        if measure and column:
            return None, "ambiguous"
        if measure:
            return measure["measure_key"], "resolved"
        if column:
            return column["column_key"], "resolved"
        return None, "unresolved"
    matches = indexes["measures"].get(("unqualified", model_key, reference["object_name"])) or []
    unique = {row["measure_key"] for row in matches}
    if len(unique) == 1:
        return next(iter(unique)), "resolved"
    if len(unique) > 1:
        return None, "ambiguous"
    return None, "unresolved"


def _add_edge(builder, env: dict, source_key: str, target_key: str | None, target_reference: str | None, relationship_type: str, evidence_type: str, resolution_status: str, derivation_method: str | None = None) -> None:
    edge_id = observation_key("relationship_edge", source_key, relationship_type, target_key or target_reference or "", env["source_observation_id"], evidence_type)
    builder.add(
        "relationship_edge",
        {
            "relationship_edge_id": edge_id,
            "source_object_key": source_key,
            "target_object_key": target_key,
            "target_reference": target_reference,
            "relationship_type": relationship_type,
            "evidence_type": evidence_type,
            "resolution_status": resolution_status,
            "derivation_method": derivation_method,
            **env,
        },
        (edge_id,),
    )


def _relationship_edges(builder, indexes: dict) -> None:
    tenant_key = builder.context.tenant_id
    dummy_env = None
    if builder.tables["workspace_observation"]:
        dummy_env = _env_from_row(builder, builder.tables["workspace_observation"][0])
    for workspace in builder.tables["workspace"]:
        env_row = next((row for row in builder.tables["workspace_observation"] if row["workspace_key"] == workspace["workspace_key"]), None)
        env = _env_from_row(builder, env_row) if env_row else dummy_env
        if env:
            _add_edge(builder, env, tenant_key, workspace["workspace_key"], workspace["workspace_id"], "tenant_contains_workspace", "derived", "resolved", "inventory_containment")
    for row in builder.tables["report_observation"]:
        env = _env_from_row(builder, row)
        if row.get("workspace_key"):
            _add_edge(builder, env, row["workspace_key"], row["report_key"], None, "workspace_contains_artifact", "derived", "resolved", "inventory_containment")
    for row in builder.tables["semantic_model_observation"]:
        env = _env_from_row(builder, row)
        if row.get("workspace_key"):
            _add_edge(builder, env, row["workspace_key"], row["model_key"], None, "workspace_contains_artifact", "derived", "resolved", "inventory_containment")
    for row in builder.tables["report_page"]:
        env_row = next((item for item in builder.tables["report_page_observation"] if item["page_key"] == row["page_key"]), None)
        if env_row:
            _add_edge(builder, _env_from_row(builder, env_row), row["report_key"], row["page_key"], row["page_name"], "report_contains_page", "definition", "resolved")
    for row in builder.tables["report_visual"]:
        env_row = next((item for item in builder.tables["report_visual_observation"] if item["visual_key"] == row["visual_key"]), None)
        if env_row:
            _add_edge(builder, _env_from_row(builder, env_row), row["page_key"], row["visual_key"], row["visual_name"], "page_contains_visual", "definition", "resolved")
    for row in builder.tables["model_table"]:
        env_row = next((item for item in builder.tables["model_table_observation"] if item["table_key"] == row["table_key"]), None)
        if env_row:
            _add_edge(builder, _env_from_row(builder, env_row), row["model_key"], row["table_key"], row["table_name"], "model_contains_table", "definition", "resolved")
    for row in builder.tables["model_column"]:
        env_row = next((item for item in builder.tables["model_column_observation"] if item["column_key"] == row["column_key"]), None)
        if env_row:
            _add_edge(builder, _env_from_row(builder, env_row), row["table_key"], row["column_key"], row["column_name"], "table_contains_column", "definition", "resolved")
    for row in builder.tables["model_measure"]:
        env_row = next((item for item in builder.tables["model_measure_observation"] if item["measure_key"] == row["measure_key"]), None)
        if env_row:
            _add_edge(builder, _env_from_row(builder, env_row), row["table_key"], row["measure_key"], row["measure_name"], "table_contains_measure", "definition", "resolved")
    for row in builder.tables["model_partition"]:
        env_row = next((item for item in builder.tables["model_partition_observation"] if item["partition_key"] == row["partition_key"]), None)
        if env_row:
            _add_edge(builder, _env_from_row(builder, env_row), row["table_key"], row["partition_key"], row["partition_name"], "table_contains_partition", "definition", "resolved")
    for row in builder.tables["model_calculation_item"]:
        env = _env_from_row(builder, row)
        _add_edge(builder, env, row["calculation_group_key"], row.get("calculation_item_id"), row.get("calculation_item_name"), "calculation_group_contains_item", "definition", "resolved")
    for row in builder.tables["report_model_binding"]:
        env = _env_from_row(builder, row)
        models = indexes["models_by_id"].get(row.get("model_id") or "") or []
        target = models[0]["model_key"] if len(models) == 1 and row.get("resolution_status") == "resolved" else None
        evidence = "direct" if row.get("binding_evidence_type") == "scanner" else "definition"
        if row.get("binding_evidence_type") == "both":
            evidence = "resolved"
        _add_edge(builder, env, row["report_key"], target, row.get("model_id"), "report_bound_to_model", evidence if target else "unresolved", row.get("resolution_status") or "unresolved")
    for row in builder.tables["report_visual_field_reference"]:
        env = _env_from_row(builder, row)
        kind = "visual_references_measure" if (row.get("reference_kind") or "") == "measure" else "visual_references_column"
        _add_edge(
            builder,
            env,
            row["visual_key"],
            row.get("resolved_object_key"),
            row.get("query_ref"),
            kind,
            "resolved" if row.get("resolution_status") == "resolved" else "unresolved",
            row.get("resolution_status") or "unresolved",
        )
    for row in builder.tables["model_relationship_observation"]:
        env = _env_from_row(builder, row)
        status = "resolved" if row.get("from_column_key") and row.get("to_column_key") else "unresolved"
        _add_edge(builder, env, row.get("from_column_key") or row["model_relationship_key"], row.get("to_column_key"), None, "model_relationship_endpoint", "direct", status)
    for row in builder.tables["workspace_capacity_assignment"]:
        env = _env_from_row(builder, row)
        capacity = indexes["capacities"].get(row.get("capacity_id") or "")
        _add_edge(builder, env, row["workspace_key"], None if capacity is None else capacity["capacity_key"], row.get("capacity_id"), "workspace_assigned_to_capacity", "direct", row.get("resolution_status") or "unresolved")
    for row in builder.tables["expression_dependency"]:
        if not row.get("target_reference"):
            continue
        env = _env_from_row(builder, row)
        model_key = _owner_model(builder, indexes, row["owner_object_key"])
        target_key = None
        status = "unresolved"
        reference = row["target_reference"]
        if "[" in reference and reference.endswith("]"):
            table_name, object_name = reference[:-1].split("[", 1)
            if table_name:
                target_key, status = _resolve_dax_reference(indexes, model_key, row["owner_object_key"], {"kind": "qualified", "table_name": table_name, "object_name": object_name, "reference": reference})
            else:
                target_key, status = _resolve_dax_reference(indexes, model_key, row["owner_object_key"], {"kind": "unqualified", "table_name": None, "object_name": object_name, "reference": reference})
        _add_edge(builder, env, row["owner_object_key"], target_key, reference, "expression_depends_on", "parsed", status, "static_dax_or_m_subset")


def _scanner_upstream(builder, indexes: dict) -> None:
    for item in builder.selected:
        observation = item["observation"]
        payload = item.get("payload")
        result = scanner_result(payload)
        if result is None:
            continue
        env = envelope(observation, builder.context.run_id, builder.lineage_for(observation))
        for workspace in result.get("workspaces") or []:
            for dataset in workspace.get("datasets") or []:
                model_id = dataset.get("id")
                if not model_id:
                    continue
                model_key = entity_key(builder.context.tenant_id, "semantic_model", model_id)
                for upstream in dataset.get("upstreamDataflows") or []:
                    target = upstream.get("targetDataflowId") if isinstance(upstream, dict) else None
                    target_key = None
                    status = "unresolved"
                    if target:
                        artifact = next((row for row in builder.tables["artifact"] if row["artifact_id"] == target), None)
                        if artifact:
                            target_key = artifact["artifact_key"]
                            status = "resolved"
                    _add_edge(builder, env, model_key, target_key, target, "model_references_upstream_dataflow", "direct", status)
                    if status != "resolved":
                        _unresolved(builder, env, model_key, target or "missing-dataflow-id", "target_not_acquired" if target else "missing_native_identifier")
                for upstream in dataset.get("upstreamDatasets") or []:
                    target = None
                    if isinstance(upstream, dict):
                        target = upstream.get("targetDatasetId") or upstream.get("datasetId")
                    models = indexes["models_by_id"].get(target or "") or []
                    target_key = models[0]["model_key"] if len(models) == 1 else None
                    status = "resolved" if target_key else "unresolved"
                    _add_edge(builder, env, model_key, target_key, target, "model_references_upstream_dataset", "direct", status)
                    if status != "resolved":
                        _unresolved(builder, env, model_key, target or "missing-dataset-id", "target_not_acquired" if target else "missing_native_identifier")


def _source_conflicts(builder, indexes: dict) -> None:
    by_workspace: dict[str, list[dict]] = {}
    for row in builder.tables["workspace_observation"]:
        by_workspace.setdefault(row["workspace_key"], []).append(row)
    for workspace_key, rows in by_workspace.items():
        latest_by_source = {}
        for row in rows:
            source_id = row.get("source_id")
            previous = latest_by_source.get(source_id)
            stamp = str(source_time(builder.observation_by_id.get(row.get("source_observation_id"))) or row.get("evidence_availability_at") or "")
            if previous is None or stamp >= previous[0]:
                latest_by_source[source_id] = (stamp, row)
        latest_ids = {item[1].get("capacity_id") for item in latest_by_source.values() if item[1].get("capacity_id")}
        if len(latest_ids) > 1:
            chosen = next((item[1] for source_id, item in latest_by_source.items() if source_id == "fabric.admin_workspaces" and item[1].get("capacity_id")), next(iter(latest_by_source.values()))[1])
            _conflict(builder, _env_from_row(builder, chosen), workspace_key, "workspace.capacity_id", chosen.get("capacity_id"), "selected")
    by_report: dict[str, list[dict]] = {}
    for row in builder.tables["report_observation"]:
        by_report.setdefault(row["report_key"], []).append(row)
    definition_refs = getattr(builder, "definition_bindings", {})
    for report_key, rows in by_report.items():
        dataset_ids = {row.get("dataset_id") for row in rows if row.get("dataset_id")}
        definition = definition_refs.get(report_key)
        if definition and definition.get("model_id"):
            dataset_ids.add(definition["model_id"])
        if len(dataset_ids) > 1:
            chosen_definition = definition.get("model_id") if definition else None
            chosen = next((row for row in rows if row.get("dataset_id")), rows[0])
            _conflict(builder, _env_from_row(builder, chosen), report_key, "report.dataset_id", chosen_definition or chosen.get("dataset_id"), "selected")
    by_table: dict[str, list[dict]] = {}
    for row in builder.tables["model_table_observation"]:
        by_table.setdefault(row["table_key"], []).append(row)
    for table_key, rows in by_table.items():
        hidden = {row.get("is_hidden") for row in rows if row.get("is_hidden") is not None}
        if len(hidden) > 1:
            chosen = next((row for row in rows if row.get("source_id") == "fabric.semantic_model_definition"), rows[0])
            _conflict(builder, _env_from_row(builder, chosen), table_key, "table.is_hidden", str(chosen.get("is_hidden")), "selected")


def _relationship_completeness(builder) -> None:
    if not builder.selected:
        return
    observation = builder.selected[0]["observation"]
    for report in builder.tables["report"]:
        bindings = [row for row in builder.tables["report_model_binding"] if row["report_key"] == report["report_key"]]
        status = "missing"
        if bindings and all(row.get("resolution_status") == "resolved" for row in bindings):
            status = "complete"
        elif bindings:
            status = "partial"
        builder.completeness(observation, "relationship", report["report_key"], status)
    unresolved = len(builder.tables["unresolved_reference"])
    builder.completeness(observation, "relationship", "lineage", "partial" if unresolved else "complete")


def _unresolved_identity(builder) -> None:
    for item in getattr(builder, "unresolved_identity", []) or []:
        env = _env_from_row(builder, item)
        _unresolved(
            builder,
            env,
            item.get("parent_key") or "unresolved-parent",
            f"{item.get('kind')}:{item.get('object_name')}",
            "unresolved_cross_format_equivalence",
        )


def _unresolved(builder, env: dict, source_key: str, target_reference: str, reason: str) -> None:
    unresolved_id = observation_key("unresolved_reference", source_key, target_reference, reason, env["source_observation_id"])
    builder.add(
        "unresolved_reference",
        {
            "unresolved_reference_id": unresolved_id,
            "source_object_key": source_key,
            "target_reference": target_reference,
            "reference_kind": reason,
            **env,
        },
        (unresolved_id,),
    )


def _conflict(builder, env: dict, entity_key_value: str, attribute_name: str, selected_value: str | None, status: str) -> None:
    conflict_id = observation_key("source_conflict", entity_key_value, attribute_name, env["source_observation_id"])
    builder.add(
        "source_conflict",
        {
            "conflict_id": conflict_id,
            "entity_key": entity_key_value,
            "attribute_name": attribute_name,
            "selected_value": selected_value,
            "conflict_status": status,
            **env,
        },
        (conflict_id,),
    )
