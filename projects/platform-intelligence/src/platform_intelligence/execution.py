"""Compose demonstration or enterprise communication providers."""

from __future__ import annotations

from pathlib import Path

from platform_intelligence.auth import EnterpriseAuthProvider, SimulatedAuthProvider
from platform_intelligence.catalog_runtime import CatalogRuntime, load_execution_config
from platform_intelligence.client import ApiClient
from platform_intelligence.endpoint_simulator import StatefulSimulator
from platform_intelligence.faults import FailureInjector
from platform_intelligence.http_transport import HttpTransport
from platform_intelligence.source_contracts import ContractError
from platform_intelligence.tenant_state import TenantState, generate_tenant_state


class ExecutionError(Exception):
    """The requested execution mode cannot start."""


def load_mode(project_root: Path, config_path: Path | None = None) -> dict:
    path = config_path or (project_root / "config" / "execution.demonstration.json")
    payload = load_execution_config(path)
    mode = payload.get("mode", "demonstration")
    if mode not in {"demonstration", "enterprise"}:
        raise ExecutionError(f"Unsupported execution mode {mode}")
    payload["mode"] = mode
    return payload


def build_client(
    project_root: Path,
    *,
    mode: str = "demonstration",
    tenant_state: TenantState | None = None,
    preview_enabled: set[str] | None = None,
    faults: FailureInjector | None = None,
    auth=None,
    transport=None,
    allow_loopback: bool = False,
    execution_config: dict | None = None,
    executable: bool = False,
) -> ApiClient:
    loader = CatalogRuntime.load_executable if executable else CatalogRuntime.load
    if mode == "demonstration":
        preview = preview_enabled or set()
        catalog = loader(project_root, preview_enabled=preview)
        state = tenant_state or generate_tenant_state()
        provider = auth or SimulatedAuthProvider()
        simulator = transport or StatefulSimulator(state, provider, preview_enabled=preview, faults=faults)
        return ApiClient(simulator, provider, catalog, allow_loopback=False)
    if mode != "enterprise":
        raise ExecutionError(f"Unsupported execution mode {mode}")
    config = execution_config or {}
    if not config.get("explicit_enterprise"):
        raise ExecutionError("Enterprise mode requires explicit selection.")
    catalog = loader(project_root, preview_enabled=preview_enabled or set())
    provider = auth or EnterpriseAuthProvider.from_environment()
    http = transport or HttpTransport(allow_loopback=allow_loopback)
    return ApiClient(http, provider, catalog, allow_loopback=allow_loopback)


def reject_unsupported(catalog: CatalogRuntime, source_id: str) -> None:
    status = catalog.eligibility(source_id)
    if status != "eligible":
        raise ContractError(f"Source {source_id} cannot execute unattended: {status}")
