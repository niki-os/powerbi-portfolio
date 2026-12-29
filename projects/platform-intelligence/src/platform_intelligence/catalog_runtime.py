"""Resolve executable request configuration from the source catalog."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from platform_intelligence.source_contracts import ContractError, load_catalog, validate_project_catalog


PREVIEW_IDS = {"fabric.admin_items", "powerbi.admin_unused_artifacts"}
UNSUPPORTED_UNATTENDED = {
    "graph.license_details",
    "powerbi.gateways",
}


@dataclass(frozen=True)
class CatalogSource:
    id: str
    family: str
    classification: str
    lifecycle_status: str
    acquisition_viability: str
    documentation_status: str
    method: str
    base_url: str
    path: str
    token_audience: str
    unattended_supported: bool
    delegated_required: bool
    application_permissions: tuple[str, ...]
    tenant_settings: tuple[str, ...]
    pagination: str
    raw: dict


class CatalogRuntime:
    def __init__(self, catalog: dict, *, preview_enabled: set[str] | None = None):
        self.catalog = catalog
        self.preview_enabled = set(preview_enabled or ())
        self.sources = {item["id"]: item for item in catalog.get("sources", [])}

    @classmethod
    def load(cls, project_root: Path, *, preview_enabled: set[str] | None = None) -> "CatalogRuntime":
        errors = validate_project_catalog(project_root)
        if errors:
            raise ContractError("; ".join(errors))
        return cls(load_catalog(project_root), preview_enabled=preview_enabled)

    @classmethod
    def load_executable(cls, project_root: Path, *, preview_enabled: set[str] | None = None) -> "CatalogRuntime":
        from platform_intelligence.catalog_execution import load_executable_catalog

        return cls(load_executable_catalog(project_root), preview_enabled=preview_enabled)

    def get(self, source_id: str) -> CatalogSource:
        raw = self.sources.get(source_id)
        if raw is None:
            raise ContractError(f"Unknown catalog source {source_id}")
        endpoint = raw.get("endpoint") or {}
        authentication = raw.get("authentication") or {}
        extraction = raw.get("extraction") or {}
        documentation = raw.get("documentation") or {}
        return CatalogSource(
            id=source_id,
            family=raw.get("family", ""),
            classification=raw.get("classification", ""),
            lifecycle_status=raw.get("lifecycle_status", ""),
            acquisition_viability=raw.get("acquisition_viability", ""),
            documentation_status=documentation.get("status", ""),
            method=endpoint.get("method", "GET"),
            base_url=endpoint.get("base_url", ""),
            path=endpoint.get("path", ""),
            token_audience=authentication.get("token_audience", ""),
            unattended_supported=bool(authentication.get("unattended_supported")),
            delegated_required=bool(authentication.get("delegated_required")),
            application_permissions=tuple(authentication.get("application_permissions") or ()),
            tenant_settings=tuple(authentication.get("tenant_settings") or ()),
            pagination=extraction.get("pagination", "none"),
            raw=raw,
        )

    def eligibility(self, source_id: str) -> str:
        source = self.get(source_id)
        if source.classification != "api":
            return "not_an_api_source"
        if source.delegated_required or not source.unattended_supported:
            return "unsupported_unattended"
        if source.acquisition_viability == "unsupported":
            return "unsupported_unattended"
        if source.id in PREVIEW_IDS or source.documentation_status == "preview":
            if source.id not in self.preview_enabled:
                return "preview_disabled"
        if source.acquisition_viability == "unresolved":
            return "unresolved"
        if source.id in UNSUPPORTED_UNATTENDED:
            return "unsupported_unattended"
        return "eligible"

    def require_eligible(self, source_id: str) -> CatalogSource:
        status = self.eligibility(source_id)
        if status != "eligible":
            raise ContractError(f"Source {source_id} is not eligible for unattended execution: {status}")
        return self.get(source_id)

    def compatibility_report(self, executable_sources: dict) -> list[str]:
        findings = []
        for source_id, spec in executable_sources.items():
            if source_id not in self.sources:
                findings.append(f"{source_id} is executable but missing from the catalog")
                continue
            catalog = self.get(source_id)
            if catalog.classification != "api":
                continue
            raw = spec.raw
            if raw.get("method") and catalog.method and raw.get("method") != catalog.method:
                findings.append(f"{source_id} method differs: registry {raw.get('method')} catalog {catalog.method}")
            if raw.get("service") and catalog.base_url and raw.get("service").rstrip("/") != catalog.base_url.rstrip("/"):
                findings.append(f"{source_id} base URL differs: registry {raw.get('service')} catalog {catalog.base_url}")
            if raw.get("path") and catalog.path and _normalize_path(raw.get("path")) != _normalize_path(catalog.path):
                findings.append(f"{source_id} path differs: registry {raw.get('path')} catalog {catalog.path}")
        return findings


def _normalize_path(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "{}", path)


def load_execution_config(path: Path) -> dict:
    if not path.is_file():
        return {"mode": "demonstration"}
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ContractError("Execution configuration must be a JSON object")
    return payload
