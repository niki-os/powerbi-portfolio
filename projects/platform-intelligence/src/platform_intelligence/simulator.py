"""Deterministic API-shaped transport. It does not call Microsoft."""

from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from platform_intelligence.models import ApiRequest, ApiResponse


def _response(status: int, payload, headers: dict | None = None) -> ApiResponse:
    if isinstance(payload, (dict, list)):
        body = json.dumps(payload).encode("utf-8")
    elif isinstance(payload, bytes):
        body = payload
    else:
        body = str(payload).encode("utf-8")
    return ApiResponse(status_code=status, headers=headers or {}, body=body, simulated=True)


def _load(fixtures: Path, name: str) -> dict:
    path = fixtures / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _query_value(request: ApiRequest, key: str) -> str | None:
    for name, value in request.query:
        if name == key:
            return value.strip("'")
    parsed = parse_qs(urlparse(request.url).query)
    values = parsed.get(key)
    if not values:
        return None
    return values[0].strip("'")


def _day(request: ApiRequest) -> str | None:
    raw = _query_value(request, "startDateTime")
    if not raw:
        return None
    return raw[:10]


class SimulatedTransport:
    """Routes requests to small smoke fixtures and optional fault scenarios."""

    origin = "simulator"
    simulated = True
    provider_type = "fixture"

    def __init__(self, fixture_dir: Path, scenario: str = "success"):
        self.fixture_dir = fixture_dir
        self.scenario = scenario
        self.calls: list[ApiRequest] = []
        self._attempts = 0
        self._status_polls = 0
        self._activity_pages = 0

    def send(self, request: ApiRequest) -> ApiResponse:
        self.calls.append(request)
        self._attempts += 1
        fault = self._fault(request)
        if fault is not None:
            return fault
        return self._success(request)

    def _fault(self, request: ApiRequest) -> ApiResponse | None:
        scenario = self.scenario
        if scenario == "throttle_then_success" and self._attempts == 1:
            return _response(429, {"error": {"code": "RequestBlocked"}}, {"Retry-After": "0"})
        if scenario == "transient_then_success" and self._attempts == 1:
            return _response(500, {"error": {"code": "Temporary"}})
        if scenario == "permanent_failure":
            return _response(404, {"error": {"code": "NotFound"}})
        if scenario == "malformed":
            return _response(200, b"{")
        if scenario == "partial_page" and "activityevents" in request.url and self._activity_pages >= 1:
            return _response(500, {"error": {"code": "PageFailed"}})
        if scenario == "scan_result_failure" and "/scanResult/" in request.url:
            return _response(500, {"error": {"code": "ResultFailed"}})
        return None

    def _success(self, request: ApiRequest) -> ApiResponse:
        path = urlparse(request.url).path
        if path.endswith("/admin/activityevents"):
            return self._activity(request)
        if path.endswith("/admin/workspaces/modified"):
            return _response(200, _load(self.fixture_dir, "powerbi.modified_workspaces"))
        if path.endswith("/admin/workspaces/getInfo"):
            return _response(202, _load(self.fixture_dir, "powerbi.workspace_scanner")["submit"])
        if "/admin/workspaces/scanStatus/" in path:
            return self._scan_status()
        if "/admin/workspaces/scanResult/" in path:
            return _response(200, _load(self.fixture_dir, "powerbi.workspace_scanner")["result"])
        if path.endswith("/refreshes"):
            return _response(200, _load(self.fixture_dir, "powerbi.refresh_history"))
        if path.endswith("/admin/capacities"):
            return _response(200, _load(self.fixture_dir, "powerbi.capacities"))
        if path.endswith("/users") and "/admin/groups/" in path:
            return _response(200, _load(self.fixture_dir, "powerbi.workspace_access"))
        if path.endswith("/gateways"):
            return _response(200, _load(self.fixture_dir, "powerbi.gateways"))
        if path.endswith("/admin/workspaces"):
            return self._token_pages(request, "fabric.admin_workspaces")
        if path.endswith("/items"):
            return self._token_pages(request, "fabric.items")
        if path.endswith("/v1.0/users"):
            return self._odata_pages(request, "graph.users")
        if path.endswith("/licenseDetails"):
            return _response(200, _load(self.fixture_dir, "graph.license_details"))
        if path.endswith("/subscribedSkus"):
            return _response(200, _load(self.fixture_dir, "graph.subscribed_skus"))
        return _response(404, {"error": {"code": "NoSimulatedRoute", "path": path}})

    def _activity(self, request: ApiRequest) -> ApiResponse:
        fixture = _load(self.fixture_dir, "powerbi.activity_events")
        day = _day(request) or "2026-04-02"
        pages = fixture["days"][day]
        if self.scenario == "empty":
            self._activity_pages += 1
            return _response(200, {"activityEventEntities": [], "continuationUri": None, "continuationToken": None, "lastResultSet": True})
        if self.scenario == "repeated_token":
            self._activity_pages += 1
            echo = request.url if "continuationToken" in request.url else request.url + "?continuationToken=repeat"
            page = {
                "activityEventEntities": [{"Id": "evt-repeat", "Activity": "ViewReport", "CreationTime": f"{day}T01:00:00"}],
                "continuationUri": echo,
                "continuationToken": "repeat",
                "lastResultSet": False,
            }
            return _response(200, page)
        token = _query_value(request, "continuationToken")
        index = 0 if token is None else 1
        if index >= len(pages):
            index = len(pages) - 1
        page = json.loads(json.dumps(pages[index]))
        if self.scenario == "duplicate_records" and index == 0:
            entities = page.get("activityEventEntities", [])
            if entities:
                page["activityEventEntities"] = entities + [dict(entities[0])]
        if self.scenario == "late_arrival" and day == "2026-04-03":
            page.setdefault("activityEventEntities", []).append(
                {
                    "Id": "evt-0403-late",
                    "Activity": "ViewReport",
                    "CreationTime": "2026-04-03T22:00:00",
                    "UserId": "late@kinfield.example",
                }
            )
        self._activity_pages += 1
        return _response(200, page)

    def _scan_status(self) -> ApiResponse:
        self._status_polls += 1
        scan_id = _load(self.fixture_dir, "powerbi.workspace_scanner")["submit"]["id"]
        if self.scenario == "scan_failed":
            status = "NotStarted" if self._status_polls == 1 else "Failed"
        elif self.scenario == "scan_timeout":
            status = "Running"
        else:
            status = "NotStarted" if self._status_polls == 1 else "Succeeded"
        return _response(200, {"id": scan_id, "status": status, "createdDateTime": "2026-04-02T00:00:00Z"})

    def _token_pages(self, request: ApiRequest, fixture_name: str) -> ApiResponse:
        fixture = _load(self.fixture_dir, fixture_name)
        token = _query_value(request, "continuationToken")
        if self.scenario == "empty":
            key = "workspaces" if "workspaces" in fixture["pages"][0] else "value"
            return _response(200, {key: [], "continuationToken": None, "continuationUri": None})
        page = fixture["pages"][0 if token is None else 1]
        return _response(200, page)

    def _odata_pages(self, request: ApiRequest, fixture_name: str) -> ApiResponse:
        fixture = _load(self.fixture_dir, fixture_name)
        if self.scenario == "empty":
            return _response(200, {"value": []})
        if "skiptoken=page2" in request.url:
            return _response(200, fixture["pages"][1])
        return _response(200, fixture["pages"][0])
