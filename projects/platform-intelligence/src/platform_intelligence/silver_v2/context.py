"""Silver v2 transformation context."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from platform_intelligence.silver_v2 import AUTHORITY_VERSION, IDENTITY_VERSION, SCHEMA_VERSION, TRANSFORM_VERSION


APPROVED_BASELINES = {
    "kinfield-metadata-acquisition-1": {
        "tenant_id": "kinfield-fictional",
        "publication_eligible": True,
    },
    "kinfield-evidence-4": {
        "tenant_id": "kinfield-fictional",
        "publication_eligible": False,
    },
    "kinfield-silver-validation-1": {
        "tenant_id": "kinfield-fictional",
        "publication_eligible": False,
    },
    "kinfield-silver-structural-validation-1": {
        "tenant_id": "kinfield-fictional",
        "publication_eligible": False,
    },
    "kinfield-silver-lineage-validation-1": {
        "tenant_id": "kinfield-fictional",
        "publication_eligible": False,
    },
    "kinfield-silver-operational-validation-1": {
        "tenant_id": "kinfield-fictional",
        "publication_eligible": False,
    },
    "kinfield-silver-integration-validation-1": {
        "tenant_id": "kinfield-fictional",
        "publication_eligible": False,
    },
    "kinfield-silver-de07a1-validation-1": {
        "tenant_id": "kinfield-fictional",
        "publication_eligible": False,
    },
    "kinfield-gold-inventory-governance-validation-1": {
        "tenant_id": "kinfield-fictional",
        "publication_eligible": False,
    },
}


@dataclass
class TransformContext:
    project_root: Path
    bronze_runtime: Path
    output_root: Path
    baseline_id: str
    cutoff: str | None
    mode: str = "full"
    domains: list[str] = field(default_factory=lambda: ["inventory", "identity", "access", "quality"])
    schema_version: str = SCHEMA_VERSION
    transform_version: str = TRANSFORM_VERSION
    identity_version: str = IDENTITY_VERSION
    authority_version: str = AUTHORITY_VERSION
    run_id: str = ""
    started_at: str = ""
    publication_eligible: bool = False
    tenant_id: str = "kinfield-fictional"
    fault: str | None = None

    def validate(self) -> None:
        if self.baseline_id not in APPROVED_BASELINES:
            raise ValueError(f"Unapproved evidence baseline {self.baseline_id}")
        expected = APPROVED_BASELINES[self.baseline_id]
        self.tenant_id = expected["tenant_id"]
        self.publication_eligible = bool(expected["publication_eligible"])
        if self.mode not in {"full", "incremental"}:
            raise ValueError(f"Unsupported transformation mode {self.mode}")
