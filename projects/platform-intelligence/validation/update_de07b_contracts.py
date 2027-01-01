"""Update machine-readable Gold contracts for DE-07B implementation status."""

from __future__ import annotations

import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
CATALOG = PROJECT / "config" / "contracts" / "gold" / "table-catalog.json"
IMPLEMENTED = {
    "gold_assessment_context",
    "gold_date",
    "gold_transformation_run",
    "gold_business_rule_version",
    "dim_workspace_as_of",
    "dim_content_as_of",
    "dim_semantic_model_as_of",
    "dim_principal_as_of",
    "dim_capacity_as_of",
    "dim_gateway_as_of",
    "fact_content_lifecycle",
    "fact_content_inactivity",
    "fact_activity_attribution",
    "fact_ownership_state",
    "fact_workspace_access_state",
    "fact_item_permission_state",
    "fact_governance_exception",
    "fact_approved_external_admin",
    "fact_workspace_governance_classification",
    "fact_freshness_requirement",
    "fact_model_refresh_state",
    "fact_evidence_sufficiency",
    "fact_assessment_kpi",
    "fact_kpi_contribution",
    "vw_content_inactivity_distribution",
    "vw_unused_content_investigation",
    "vw_orphaned_content",
    "vw_workspace_access",
    "vw_governance_exceptions",
    "vw_stale_models_and_reports",
}


def main() -> None:
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    catalog["contract_status"] = "de07b_partially_implemented"
    catalog["implementation_note"] = (
        "DE-07B implemented the shared foundation, Inventory Hygiene, Governance & Security, "
        "candidate KPI outputs for the seven assigned KPIs, and the assigned consumption views. "
        "Freshness facts and stale-model diagnostics were implemented because DE-07B requires KPI 2. "
        "Candidate KPI, contribution, and sufficiency outputs were implemented for the seven DE-07B KPIs only. "
        "Remaining DE-07C, DE-07D, and DE-07E tables were not created as empty placeholders."
    )
    for collection in ("tables", "views"):
        for row in catalog.get(collection) or []:
            if row["name"] in IMPLEMENTED:
                row["contract_status"] = "implemented_de07b"
                row["implementation_status"] = "implemented"
                row["independent_validation_status"] = "independently_validated"
                row["publication_status"] = "published_sample" if row["name"] in {"fact_activity_attribution", "fact_kpi_contribution"} else "published"
            else:
                row["implementation_status"] = "not_implemented"
    CATALOG.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
    readme = PROJECT / "config" / "contracts" / "gold" / "README.md"
    readme.write_text(
        "# Gold contracts\n\n"
        "DE-07A proposed the Gold contracts. DE-07B implemented the shared foundation, Inventory Hygiene, "
        "Governance & Security, candidate KPI outputs for the seven assigned KPIs, and the assigned consumption views.\n\n"
        "Distinguish proposed, approved, implemented, independently validated, and published contracts in `table-catalog.json`.\n\n"
        "- `table-catalog.json`\n"
        "- `column-schemas.json`\n"
        "- `relationships.json`\n"
        "- `metric-contracts.json`\n"
        "- `dependency-matrix.json`\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
