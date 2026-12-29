"""Focused DE-03 communication, authentication, transport, and simulator tests."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from platform_intelligence.auth import AuthenticationError, EnterpriseAuthProvider, SimulatedAuthProvider
from platform_intelligence.catalog_runtime import CatalogRuntime
from platform_intelligence.client import ApiClient
from platform_intelligence.clock import FixedClock, RecordingSleeper
from platform_intelligence.destinations import DestinationError, validate_continuation_url
from platform_intelligence.endpoint_simulator import StatefulSimulator
from platform_intelligence.execution import ExecutionError, build_client
from platform_intelligence.faults import FailureInjector, FaultRule
from platform_intelligence.http_transport import HttpTransport
from platform_intelligence.models import ApiRequest
from platform_intelligence.retry import RetryPolicy, send_with_retry
from platform_intelligence.tenant_state import generate_tenant_state

ROOT = Path(__file__).resolve().parents[2]
CLOCK = FixedClock(datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc))


def _client(preview=None, auth=None, faults=None, state=None):
    state = state or generate_tenant_state()
    auth = auth or SimulatedAuthProvider(CLOCK)
    catalog = CatalogRuntime.load(ROOT, preview_enabled=set(preview or ()))
    simulator = StatefulSimulator(state, auth, preview_enabled=set(preview or ()), faults=faults)
    return ApiClient(simulator, auth, catalog), state, simulator


def test_simulated_tokens_are_family_specific_and_cached():
    auth = SimulatedAuthProvider(CLOCK)
    first = auth.acquire("powerbi", "https://analysis.windows.net/powerbi/api")
    second = auth.acquire("powerbi", "https://analysis.windows.net/powerbi/api")
    graph = auth.acquire("graph", "https://graph.microsoft.com")
    assert first.token == second.token
    assert first.token.startswith("sim.powerbi.")
    assert graph.token.startswith("sim.graph.")
    assert first.fictional is True
    assert auth.acquisitions == 2


def test_wrong_audience_token_is_rejected():
    client, _, _ = _client(auth=SimulatedAuthProvider(CLOCK, scenario="wrong_audience"))
    response = client.execute_source("powerbi.capacities")
    assert response.status_code == 401


def test_expired_token_is_renewed_once():
    auth = SimulatedAuthProvider(CLOCK, scenario="expired")
    client, _, simulator = _client(auth=auth)
    response = client.execute_source("powerbi.capacities")
    assert response.status_code == 200
    assert len(simulator.calls) == 2


def test_graph_permission_is_required():
    auth = SimulatedAuthProvider(CLOCK, permissions=set())
    client, _, _ = _client(auth=auth)
    response = client.execute_source("graph.users")
    assert response.status_code == 403


def test_disabled_tenant_setting_blocks_admin_api():
    auth = SimulatedAuthProvider(CLOCK, tenant_settings={"Service principals can access read-only admin APIs": False})
    client, _, _ = _client(auth=auth)
    response = client.execute_source("powerbi.capacities")
    assert response.status_code == 403


def test_powerbi_token_cannot_call_graph():
    client, _, simulator = _client()
    token = client.auth.acquire("powerbi", "https://analysis.windows.net/powerbi/api")
    request = ApiRequest(
        "GET",
        "https://graph.microsoft.com/v1.0/users",
        (),
        None,
        "graph.users",
        headers=(("Authorization", f"Bearer {token.token}"),),
        family="graph",
    )
    response = simulator.send(request)
    assert response.status_code == 401


def test_unsupported_and_preview_sources_are_rejected_before_extraction():
    catalog = CatalogRuntime.load(ROOT)
    assert catalog.eligibility("graph.license_details") == "unsupported_unattended"
    assert catalog.eligibility("powerbi.gateways") == "unsupported_unattended"
    assert catalog.eligibility("fabric.admin_items") == "preview_disabled"
    enabled = CatalogRuntime.load(ROOT, preview_enabled={"fabric.admin_items"})
    assert enabled.eligibility("fabric.admin_items") == "eligible"


def test_activity_pages_without_last_result_set():
    client, state, _ = _client()
    first = client.execute_source(
        "powerbi.activity_events",
        query=(("startDateTime", "'2026-12-15T00:00:00Z'"), ("endDateTime", "'2026-12-15T23:59:59Z'")),
    )
    payload = first.json_body()
    assert first.status_code == 200
    assert "lastResultSet" not in payload
    assert payload["continuationUri"]
    ids = [item["Id"] for item in payload["activityEventEntities"]]
    uri = payload.get("continuationUri")
    pages = 1
    while uri:
        nxt = client.send(ApiRequest("GET", uri, (), None, "powerbi.activity_events", family="powerbi"))
        body = nxt.json_body()
        ids.extend(item["Id"] for item in body["activityEventEntities"])
        uri = body.get("continuationUri")
        pages += 1
    expected = [item["Id"] for item in state.activity if item["CreationTime"].startswith("2026-12-15")]
    assert pages >= 2
    assert ids == expected
    assert len(set(ids)) == len(ids)


def test_scanner_returns_only_requested_workspaces():
    client, state, simulator = _client()
    requested = [state.workspaces[0]["id"], state.workspaces[1]["id"]]
    submitted = client.execute_source("powerbi.workspace_scanner", body={"workspaces": requested})
    assert submitted.status_code == 202
    scan_id = submitted.json_body()["id"]
    status_url = f"https://api.powerbi.com/v1.0/myorg/admin/workspaces/scanStatus/{scan_id}"
    client.send(ApiRequest("GET", status_url, (), None, "powerbi.workspace_scanner", family="powerbi"))
    client.send(ApiRequest("GET", status_url, (), None, "powerbi.workspace_scanner", family="powerbi"))
    result = client.send(ApiRequest("GET", f"https://api.powerbi.com/v1.0/myorg/admin/workspaces/scanResult/{scan_id}", (), None, "powerbi.workspace_scanner", family="powerbi"))
    returned = [item["id"] for item in result.json_body()["workspaces"]]
    assert returned == requested
    assert state.workspaces[2]["id"] not in returned
    assert simulator.scan_jobs[scan_id]["workspaces"] == requested


def test_modified_since_filters_workspaces():
    client, state, _ = _client()
    response = client.execute_source("powerbi.modified_workspaces", query=(("modifiedSince", "2026-12-10T12:00:00Z"),))
    returned = {item["id"] for item in response.json_body()}
    expected = {
        item["id"]
        for item in state.workspaces
        if item["modifiedDateTime"] >= "2026-12-10T12:00:00Z"
    }
    assert returned == expected
    assert len(returned) < len(state.workspaces)


def test_resource_scoped_items_and_refresh_history():
    client, state, _ = _client()
    allowed = state.workspaces[0]["id"]
    denied = state.workspaces[1]["id"]
    ok = client.send(ApiRequest("GET", f"https://api.fabric.microsoft.com/v1/workspaces/{allowed}/items", (), None, "fabric.items", family="fabric"))
    blocked = client.send(ApiRequest("GET", f"https://api.fabric.microsoft.com/v1/workspaces/{denied}/items", (), None, "fabric.items", family="fabric"))
    assert ok.status_code == 200
    assert blocked.status_code == 403
    dataset = next(item for item in state.datasets if item["workspaceId"] == allowed)
    history = client.send(
        ApiRequest(
            "GET",
            f"https://api.powerbi.com/v1.0/myorg/groups/{allowed}/datasets/{dataset['id']}/refreshes",
            (("$top", "60"),),
            None,
            "powerbi.refresh_history",
            family="powerbi",
        )
    )
    denied_history = client.send(
        ApiRequest(
            "GET",
            f"https://api.powerbi.com/v1.0/myorg/groups/{denied}/datasets/{state.datasets[1]['id']}/refreshes",
            (("$top", "60"),),
            None,
            "powerbi.refresh_history",
            family="powerbi",
        )
    )
    assert history.status_code == 200
    assert denied_history.status_code == 403


def test_group_members_omit_service_principals():
    client, state, _ = _client()
    response = client.send(
        ApiRequest("GET", f"https://graph.microsoft.com/v1.0/groups/{state.groups[0]['id']}/members", (), None, "graph.group_members", family="graph")
    )
    types = {item["@odata.type"] for item in response.json_body()["value"]}
    assert "#microsoft.graph.servicePrincipal" not in str(response.json_body())
    assert types


def test_license_assignments_and_skus():
    client, state, _ = _client()
    users = client.execute_source(
        "graph.user_license_assignments",
        query=(("$select", "id,assignedLicenses,licenseAssignmentStates"),),
    )
    skus = client.execute_source("graph.subscribed_skus")
    assert users.status_code == 200
    assert skus.status_code == 200
    page = users.json_body()["value"][0]
    assert "assignedLicenses" in page
    assert "licenseAssignmentStates" in page
    assert skus.json_body()["value"][0]["skuId"] == state.skus[0]["skuId"]


def test_preview_disabled_then_enabled():
    client, _, _ = _client()
    disabled = client.send(ApiRequest("GET", "https://api.fabric.microsoft.com/v1/admin/items", (), None, "", family="fabric"))
    assert disabled.status_code == 404
    enabled, _, _ = _client(preview={"fabric.admin_items"})
    response = enabled.send(ApiRequest("GET", "https://api.fabric.microsoft.com/v1/admin/items", (), None, "", family="fabric"))
    assert response.status_code == 200
    assert "itemEntities" in response.json_body()


def test_unimplemented_route_fails_explicitly():
    client, _, simulator = _client()
    token = client.auth.acquire("powerbi", "https://analysis.windows.net/powerbi/api")
    response = simulator.send(
        ApiRequest("GET", "https://api.powerbi.com/v1.0/myorg/admin/not-a-real-endpoint", headers=(("Authorization", f"Bearer {token.token}"),), family="powerbi")
    )
    assert response.status_code == 404
    assert response.json_body()["error"]["code"] == "NoImplementedRoute"


def test_continuation_url_rejects_untrusted_host():
    with pytest.raises(DestinationError):
        validate_continuation_url("https://evil.example/steal", "powerbi")


def test_http_transport_against_local_server():
    captured = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            captured["path"] = self.path
            captured["auth"] = self.headers.get("Authorization")
            body = b'{"value":[{"id":"local-1"}]}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("X-Test", "1")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            return

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        transport = HttpTransport(allow_loopback=True, timeout_seconds=5)
        response = transport.send(
            ApiRequest("GET", f"http://127.0.0.1:{server.server_port}/v1.0/myorg/admin/capacities", (("top", "1"),), None, "powerbi.capacities", family="powerbi")
        )
        assert response.status_code == 200
        assert response.body == b'{"value":[{"id":"local-1"}]}'
        assert response.headers.get("x-test") == "1" or response.headers.get("X-Test") == "1"
        assert "top=1" in captured["path"]
        assert response.origin == "enterprise_http"
        assert response.simulated is False
    finally:
        server.shutdown()
        transport.close()


def test_http_transport_refuses_disabled_tls():
    with pytest.raises(ValueError):
        HttpTransport(verify_tls=False)


def test_enterprise_mode_requires_explicit_selection():
    with pytest.raises(ExecutionError):
        build_client(ROOT, mode="enterprise", execution_config={"mode": "enterprise"})


def test_enterprise_auth_uses_mocked_credential_and_caches():
    class Token:
        def __init__(self):
            self.token = "mocked-enterprise-token"
            self.expires_on = int((CLOCK.now() + timedelta(hours=1)).timestamp())

    class Credential:
        def __init__(self):
            self.calls = []

        def get_token(self, scope):
            self.calls.append(scope)
            return Token()

    credential = Credential()
    auth = EnterpriseAuthProvider("tenant", "client", credential, CLOCK)
    first = auth.acquire("graph", "https://graph.microsoft.com")
    second = auth.acquire("graph", "https://graph.microsoft.com")
    assert first.token == second.token
    assert credential.calls == ["https://graph.microsoft.com/.default"]
    auth.invalidate("graph")
    auth.renew("graph", "https://graph.microsoft.com")
    with pytest.raises(AuthenticationError):
        auth.renew("graph", "https://graph.microsoft.com")


def test_throttle_retry_then_success():
    faults = FailureInjector([FaultRule(source_id="powerbi.capacities", kind="http_429", retry_after="0", once=True)], enabled=True)
    client, _, _ = _client(faults=faults)
    outcome = send_with_retry(client, ApiRequest("GET", "https://api.powerbi.com/v1.0/myorg/admin/capacities", (), None, "powerbi.capacities", family="powerbi"), RetryPolicy(3, 0, 30), RecordingSleeper())
    assert outcome.error_class == "none"
    assert outcome.throttles == 1
    assert outcome.response.status_code == 200


def test_non_idempotent_post_is_not_retried_on_500():
    class Transport:
        def __init__(self):
            self.calls = 0

        def send(self, request):
            self.calls += 1
            from platform_intelligence.models import ApiResponse

            return ApiResponse(500, {}, b"{}", simulated=True)

    transport = Transport()
    outcome = send_with_retry(transport, ApiRequest("POST", "https://api.powerbi.com/v1.0/myorg/admin/workspaces/getInfo", body={"workspaces": ["a"]}), RetryPolicy(3, 0, 30), RecordingSleeper())
    assert transport.calls == 1
    assert outcome.error_class == "permanent_failure"


def test_tenant_state_is_deterministic():
    first = generate_tenant_state(seed=7)
    second = generate_tenant_state(seed=7)
    assert first.to_dict() == second.to_dict()
    assert generate_tenant_state(seed=8).workspaces[0]["id"] != first.workspaces[0]["id"]


def test_shared_client_works_with_http_and_simulator():
    client, _, _ = _client()
    simulated = client.execute_source("powerbi.capacities")
    assert simulated.status_code == 200

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = json.dumps({"value": [{"id": "http-capacity"}]}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            return

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    class MockAuth(SimulatedAuthProvider):
        provider_type = "mocked_enterprise"

    try:
        catalog = CatalogRuntime.load(ROOT)
        http = HttpTransport(allow_loopback=True)
        enterprise = ApiClient(http, MockAuth(CLOCK), catalog, allow_loopback=True)
        response = enterprise.send(
            ApiRequest("GET", f"http://127.0.0.1:{server.server_port}/v1.0/myorg/admin/capacities", (), None, "powerbi.capacities", family="powerbi")
        )
        assert response.status_code == 200
        assert response.json_body()["value"][0]["id"] == "http-capacity"
        assert response.origin == "enterprise_http"
    finally:
        server.shutdown()
        http.close()
