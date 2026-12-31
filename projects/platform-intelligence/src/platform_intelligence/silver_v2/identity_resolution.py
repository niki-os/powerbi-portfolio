"""Cross-format structural identity reconciliation for DE-06D."""

from __future__ import annotations

from platform_intelligence.silver_v2.identity import observation_key, structural_object_key, subartifact_key


def source_observation_time(observation: dict | None) -> str | None:
    timing = (observation or {}).get("timing") or {}
    return timing.get("source_observation_time")


def source_time(observation: dict | None) -> str | None:
    timing = (observation or {}).get("timing") or {}
    return timing.get("source_observation_time") or timing.get("evidence_availability_time")


def record_structural_object(builder, observation: dict, *, kind: str, model_key: str, table_name: str, object_name: str, object_key: str, parent_key: str, lineage_tag: str | None) -> None:
    if not hasattr(builder, "structural_identity"):
        builder.structural_identity = []
    builder.structural_identity.append(
        {
            "kind": kind,
            "model_key": model_key,
            "table_name": table_name,
            "object_name": object_name,
            "object_key": object_key,
            "parent_key": parent_key,
            "lineage_tag": lineage_tag,
            "source_observation_id": observation.get("observation_id"),
            "evidence_availability_at": ((observation.get("timing") or {}).get("evidence_availability_time")),
            "source_observation_time": source_time(observation),
            "completeness_status": ((observation.get("outcome") or {}).get("completeness") or "unknown"),
        }
    )


def reconcile_structural_identity(builder) -> None:
    evidence = getattr(builder, "structural_identity", []) or []
    if not evidence:
        builder.model_object_snapshots = []
        return
    table_map = _canonical_map(evidence, "table")
    column_map = _canonical_map(evidence, "column", parent_remap=table_map)
    measure_map = _canonical_map(evidence, "measure", parent_remap=table_map)
    _apply_table_remap(builder, table_map, evidence)
    _apply_child_remap(builder, "column", column_map, table_map)
    _apply_child_remap(builder, "measure", measure_map, table_map)
    _remap_partitions_and_hierarchies(builder, table_map)
    _remap_expressions(builder, {**column_map, **measure_map})
    _update_latest_names(builder, evidence, table_map, column_map, measure_map)
    builder.model_object_snapshots = _snapshots(evidence, table_map, column_map, measure_map)
    builder.unresolved_identity = _unresolved_equivalences(evidence, table_map)


def _canonical_map(evidence: list[dict], kind: str, parent_remap: dict[str, str] | None = None) -> dict[str, str]:
    rows = [row for row in evidence if row["kind"] == kind]
    groups: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        parent = row["model_key"] if kind == "table" else row["parent_key"]
        if parent_remap:
            parent = parent_remap.get(parent, parent)
        name = row["object_name"] if kind == "table" else row["object_name"]
        groups.setdefault((parent, name), []).append({**row, "canonical_parent": parent})
    tag_groups: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        parent = row["model_key"] if kind == "table" else row["parent_key"]
        if parent_remap:
            parent = parent_remap.get(parent, parent)
        if row.get("lineage_tag"):
            tag_groups.setdefault((parent, str(row["lineage_tag"])), []).append({**row, "canonical_parent": parent})
    mapping: dict[str, str] = {}
    object_type = {"table": "model_table", "column": "model_column", "measure": "model_measure"}[kind]
    for (parent, tag), items in tag_groups.items():
        canonical = structural_object_key(parent, object_type, items[0]["object_name"], tag)
        for item in items:
            mapping[item["object_key"]] = canonical
    for (parent, name), items in groups.items():
        tags = {str(item["lineage_tag"]) for item in items if item.get("lineage_tag")}
        name_key = subartifact_key(parent, object_type, name)
        if len(tags) == 1:
            canonical = structural_object_key(parent, object_type, name, next(iter(tags)))
            mapping[name_key] = canonical
            for item in items:
                mapping[item["object_key"]] = canonical
        elif len(tags) > 1:
            for item in items:
                mapping.setdefault(item["object_key"], item["object_key"])
            mapping[name_key] = name_key
        else:
            for item in items:
                mapping[item["object_key"]] = name_key
            mapping[name_key] = name_key
    return mapping


def _apply_table_remap(builder, table_map: dict[str, str], evidence: list[dict]) -> None:
    tables = []
    seen = set()
    for row in builder.tables["model_table"]:
        new_key = table_map.get(row["table_key"], row["table_key"])
        if new_key in seen:
            continue
        seen.add(new_key)
        tables.append({**row, "table_key": new_key})
    builder.tables["model_table"] = tables
    builder.seen["model_table"] = {(row["table_key"],) for row in tables}
    for row in builder.tables["model_table_observation"]:
        row["table_key"] = table_map.get(row["table_key"], row["table_key"])
    for item in evidence:
        if item["kind"] == "table":
            item["object_key"] = table_map.get(item["object_key"], item["object_key"])
        else:
            item["parent_key"] = table_map.get(item["parent_key"], item["parent_key"])


def _apply_child_remap(builder, kind: str, key_map: dict[str, str], table_map: dict[str, str]) -> None:
    table_name = "model_column" if kind == "column" else "model_measure"
    key_name = "column_key" if kind == "column" else "measure_key"
    observation_name = f"{table_name}_observation"
    rows = []
    seen = set()
    for row in builder.tables[table_name]:
        new_key = key_map.get(row[key_name], row[key_name])
        new_table = table_map.get(row["table_key"], row["table_key"])
        if new_key in seen:
            continue
        seen.add(new_key)
        rows.append({**row, key_name: new_key, "table_key": new_table})
    builder.tables[table_name] = rows
    builder.seen[table_name] = {(row[key_name],) for row in rows}
    for row in builder.tables[observation_name]:
        row[key_name] = key_map.get(row[key_name], row[key_name])
    if kind == "column":
        for row in builder.tables["model_relationship_observation"]:
            if row.get("from_column_key"):
                row["from_column_key"] = key_map.get(row["from_column_key"], row["from_column_key"])
            if row.get("to_column_key"):
                row["to_column_key"] = key_map.get(row["to_column_key"], row["to_column_key"])


def _remap_partitions_and_hierarchies(builder, table_map: dict[str, str]) -> None:
    partition_map = {}
    partitions = []
    seen = set()
    for row in builder.tables["model_partition"]:
        new_table = table_map.get(row["table_key"], row["table_key"])
        new_key = subartifact_key(new_table, "model_partition", row["partition_name"])
        partition_map[row["partition_key"]] = new_key
        if new_key in seen:
            continue
        seen.add(new_key)
        partitions.append({**row, "partition_key": new_key, "table_key": new_table})
    builder.tables["model_partition"] = partitions
    builder.seen["model_partition"] = {(row["partition_key"],) for row in partitions}
    for row in builder.tables["model_partition_observation"]:
        row["partition_key"] = partition_map.get(row["partition_key"], row["partition_key"])
    for row in builder.tables["model_hierarchy"]:
        old_table = row["table_key"]
        new_table = table_map.get(old_table, old_table)
        if new_table != old_table:
            row["table_key"] = new_table
            row["hierarchy_id"] = observation_key("model_hierarchy", new_table, row["hierarchy_name"], row["source_observation_id"])
    builder.partition_key_map = partition_map
    _remap_expressions(builder, partition_map)


def _remap_expressions(builder, key_map: dict[str, str]) -> None:
    rows = []
    seen = set()
    for row in builder.tables["model_expression"]:
        owner = key_map.get(row["owner_object_key"], row["owner_object_key"])
        expression_id = observation_key("model_expression", owner, row["expression_kind"], row["source_observation_id"])
        if expression_id in seen:
            continue
        seen.add(expression_id)
        rows.append({**row, "owner_object_key": owner, "expression_id": expression_id})
    builder.tables["model_expression"] = rows
    builder.seen["model_expression"] = {(row["expression_id"],) for row in rows}


def _update_latest_names(builder, evidence: list[dict], table_map: dict[str, str], column_map: dict[str, str], measure_map: dict[str, str]) -> None:
    latest = {}
    for item in evidence:
        key_map = {"table": table_map, "column": column_map, "measure": measure_map}[item["kind"]]
        canonical = key_map.get(item["object_key"], item["object_key"])
        stamp = (item.get("source_observation_time") or item.get("evidence_availability_at") or "", item.get("source_observation_id") or "")
        previous = latest.get((item["kind"], canonical))
        if previous is None or stamp >= previous[0]:
            latest[(item["kind"], canonical)] = (stamp, item["object_name"])
    for row in builder.tables["model_table"]:
        name = latest.get(("table", row["table_key"]))
        if name:
            row["table_name"] = name[1]
    for row in builder.tables["model_column"]:
        name = latest.get(("column", row["column_key"]))
        if name:
            row["column_name"] = name[1]
    for row in builder.tables["model_measure"]:
        name = latest.get(("measure", row["measure_key"]))
        if name:
            row["measure_name"] = name[1]


def _snapshots(evidence: list[dict], table_map: dict[str, str], column_map: dict[str, str], measure_map: dict[str, str]) -> list[dict]:
    snapshots = []
    for item in evidence:
        key_map = {"table": table_map, "column": column_map, "measure": measure_map}[item["kind"]]
        snapshots.append({**item, "object_key": key_map.get(item["object_key"], item["object_key"])})
    return snapshots


def _unresolved_equivalences(evidence: list[dict], table_map: dict[str, str]) -> list[dict]:
    unresolved = []
    for kind in ("table", "column", "measure"):
        groups: dict[tuple[str, str], list[dict]] = {}
        for row in evidence:
            if row["kind"] != kind:
                continue
            parent = row["model_key"] if kind == "table" else table_map.get(row["parent_key"], row["parent_key"])
            groups.setdefault((parent, row["object_name"]), []).append(row)
        for (parent, name), items in groups.items():
            tags = {str(item["lineage_tag"]) for item in items if item.get("lineage_tag")}
            if len(tags) > 1:
                unresolved.append(
                    {
                        "kind": kind,
                        "parent_key": parent,
                        "object_name": name,
                        "lineage_tags": sorted(tags),
                        "source_observation_id": items[-1].get("source_observation_id"),
                        "evidence_availability_at": items[-1].get("evidence_availability_at"),
                        "object_keys": sorted({item["object_key"] for item in items}),
                    }
                )
    return unresolved
