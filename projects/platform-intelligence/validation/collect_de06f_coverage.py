"""Collect unresolved-reference, parser, and metadata coverage for DE-06F."""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.silver_v2.storage import table_to_rows

ROOT = Path(__file__).resolve().parents[1]
META = ROOT / "runtime" / "de06f-metadata-silver" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current"
HIST = ROOT / "runtime" / "de06f-historical-silver" / "kinfield-evidence-4" / "silver-schema-0" / "current"


def load(current: Path, name: str, restricted: bool = False) -> list[dict]:
    folder = current / ("restricted" if restricted else "tables")
    path = folder / f"{name}.parquet"
    if not path.is_file():
        return []
    return table_to_rows(pq.read_table(path))


def main() -> int:
    unresolved = load(META, "unresolved_reference")
    relationships = load(META, "model_relationship_observation")
    relationship_keys = load(META, "model_relationship")
    dependencies = load(META, "expression_dependency")
    expressions = load(META, "model_expression", restricted=True)
    outcomes = load(META, "parser_outcome")
    unresolved_rel = [row for row in relationships if not row.get("from_column_key") or not row.get("to_column_key")]
    unresolved_dep = [row for row in dependencies if (row.get("parser_status") or "") in {"unresolved", "unsupported", "dynamic", "partial"} or not row.get("target_reference")]
    native_refs = sorted({row.get("target_reference") for row in unresolved if row.get("target_reference")})
    dep_by_owner = {}
    for row in dependencies:
        dep_by_owner.setdefault(row.get("owner_object_key"), []).append(row)
    expression_coverage = Counter()
    for row in expressions:
        related = dep_by_owner.get(row.get("owner_object_key")) or []
        statuses = {item.get("parser_status") for item in related}
        if not related:
            expression_coverage["not_examined_or_no_dependency_rows"] += 1
        elif statuses <= {"parsed", "resolved"}:
            expression_coverage["fully_analyzed_supported_subset"] += 1
        elif "unsupported" in statuses:
            expression_coverage["unsupported"] += 1
        elif "dynamic" in statuses:
            expression_coverage["dynamic"] += 1
        elif "unresolved" in statuses:
            expression_coverage["unresolved"] += 1
        else:
            expression_coverage["partially_analyzed"] += 1
    owners = {row.get("owner_object_key") for row in expressions}
    matrix_path = ROOT / "docs" / "engineering" / "de06c-evidence" / "attribute-validation-matrix.csv"
    matrix_rows = []
    if matrix_path.is_file():
        with matrix_path.open(encoding="utf-8", newline="") as handle:
            matrix_rows = list(csv.DictReader(handle))
    mapping_path = ROOT / "docs" / "engineering" / "silver-metadata-acquisition-mapping.md"
    result = {
        "unresolved_reference_records": len(unresolved),
        "distinct_unresolved_native_references": len(native_refs),
        "unresolved_reference_observations": len({(row.get("source_observation_id"), row.get("target_reference")) for row in unresolved}),
        "unresolved_relationship_observations": len(unresolved_rel),
        "relationship_observations": len(relationships),
        "canonical_relationships": len(relationship_keys),
        "unresolved_dependency_rows": len([row for row in dependencies if (row.get("parser_status") or "") != "parsed"]),
        "dependency_rows": len(dependencies),
        "dependency_parser_status": dict(Counter(row.get("parser_status") or "unknown" for row in dependencies)),
        "expression_observations": len(expressions),
        "canonical_expression_owners": len(owners),
        "expression_coverage": dict(expression_coverage),
        "parser_outcomes": len(outcomes),
        "parser_outcome_status": dict(Counter(row.get("parser_status") or "unknown" for row in outcomes)),
        "historical_unresolved_reference_records": len(load(HIST, "unresolved_reference")),
        "historical_access_assignments": pq.read_table(HIST / "tables" / "workspace_role_assignment.parquet").num_rows,
        "attribute_matrix_rows": len(matrix_rows),
        "mapping_doc_present": mapping_path.is_file(),
        "unresolved_targets": native_refs,
        "shared_unresolved_targets": [target for target, count in Counter(row.get("target_reference") for row in unresolved).items() if count > 1],
    }
    out = ROOT / "docs" / "engineering" / "de06f-evidence" / "coverage-reconciliation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
