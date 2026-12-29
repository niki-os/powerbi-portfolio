"""Read generated Kinfield fixtures. This module does not import the generator."""

from __future__ import annotations

import json
from pathlib import Path

from platform_intelligence.models import ApiRequest, ApiResponse
from platform_intelligence.simulator import SimulatedTransport, _response


class KinfieldTransport(SimulatedTransport):
    """Historical fixture transport. Request URLs select the entity. observation_at selects the snapshot."""

    origin = "simulator"
    evidence_origin = "historical_fixture"

    def __init__(self, fixture_dir: Path, scenario: str = "success", observation_at: str | None = None):
        super().__init__(fixture_dir, scenario)
        self.observation_at = observation_at
        self._cache: dict[str, object] = {}
        self._polls: dict[str, int] = {}
        self.last_source_coverage = "complete"

    def send(self, request: ApiRequest) -> ApiResponse:
        self.calls.append(request)
        self._attempts += 1
        self.last_source_coverage = "complete"
        fault = self._fault(request)
        if fault is not None:
            return fault
        return self._kinfield(request)

    def _read(self, relative: str):
        if relative not in self._cache:
            path = self.fixture_dir / relative
            self._cache[relative] = json.loads(path.read_text(encoding="utf-8"))
        return self._cache[relative]

    def _day(self) -> str:
        if self.observation_at:
            return self.observation_at[:10]
        return "2026-12-15"

    def _kinfield(self, request: ApiRequest) -> ApiResponse:
        path = request.url.split("?", 1)[0]
        if path.endswith("/admin/activityevents"):
            return self._activity(request)
        if path.endswith("/admin/workspaces/modified"):
            return _response(200, self._read(f"api/scanner/{self._day()}.json")["modified"])
        if path.endswith("/admin/workspaces/getInfo"):
            return _response(202, self._read(f"api/scanner/{self._day()}.json")["submit"])
        if "/admin/workspaces/scanStatus/" in path:
            return self._scan_status(path.rsplit("/", 1)[-1])
        if "/admin/workspaces/scanResult/" in path:
            return _response(200, self._read(f"api/scanner/{self._day()}.json")["result"])
        if path.endswith("/refreshes"):
            return self._refreshes(path)
        if path.endswith("/admin/capacities"):
            return _response(200, self._read(f"api/capacities/{self._day()}.json"))
        if path.endswith("/users") and "/admin/groups/" in path:
            workspace_id = path.split("/admin/groups/")[1].split("/users")[0]
            payload = self._read(f"api/access/{self._day()}.json")[workspace_id]
            return _response(200, payload)
        if path.endswith("/gateways"):
            return _response(200, self._read(f"api/gateways/{self._day()}.json"))
        if path.endswith("/admin/workspaces"):
            return self._token_from_file(request, f"api/fabric-workspaces/{self._day()}.json")
        if path.endswith("/items"):
            workspace_id = path.split("/workspaces/")[1].split("/items")[0]
            return self._token_from_value(request, self._read(f"api/items/{self._day()}.json")[workspace_id])
        if path.endswith("/v1.0/users"):
            return self._odata_from_file(request, f"api/users/{self._day()}.json")
        if path.endswith("/licenseDetails"):
            user_id = path.split("/users/")[1].split("/licenseDetails")[0]
            return _response(200, self._read("api/licenses.json")[user_id])
        if path.endswith("/subscribedSkus"):
            return _response(200, self._read(f"api/subscribed-skus/{self._day()}.json"))
        return _response(404, {"error": {"code": "NoSimulatedRoute", "path": path}})

    def _activity(self, request: ApiRequest) -> ApiResponse:
        from platform_intelligence.simulator import _query_value

        raw = _query_value(request, "startDateTime")
        day = (raw or self._day())[:10]
        relative = f"api/activity/{day}.json"
        if not (self.fixture_dir / relative).is_file():
            self.last_source_coverage = "missing"
            return _response(404, {"error": {"code": "EvidenceGap", "day": day}})
        fixture = self._read(relative)
        token = _query_value(request, "continuationToken")
        index = 0 if token is None else int(str(token).split("-")[-1]) - 1
        pages = fixture["pages"]
        if index < 0 or index >= len(pages):
            self.last_source_coverage = "invalid"
            return _response(404, {"error": {"code": "ContinuationNotFound"}})
        return _response(200, pages[index])

    def _refreshes(self, path: str) -> ApiResponse:
        dataset_id = path.split("/datasets/")[1].split("/refreshes")[0]
        rows = list(self._read("api/refreshes.json").get(dataset_id, []))
        cutoff = self.observation_at or "2026-12-15T23:59:59Z"
        eligible = [row for row in rows if row.get("startTime", "") <= cutoff]
        eligible.sort(key=lambda row: row.get("startTime", ""), reverse=True)
        if len(eligible) > 60:
            self.last_source_coverage = "truncated"
            eligible = eligible[:60]
        return _response(200, {"value": eligible})

    def _scan_status(self, scan_id: str) -> ApiResponse:
        self._polls[scan_id] = self._polls.get(scan_id, 0) + 1
        if self.scenario == "scan_failed":
            status = "NotStarted" if self._polls[scan_id] == 1 else "Failed"
        elif self.scenario == "scan_timeout":
            status = "Running"
        else:
            status = "NotStarted" if self._polls[scan_id] == 1 else "Succeeded"
        return _response(200, {"id": scan_id, "status": status, "createdDateTime": f"{self._day()}T00:00:00Z"})

    def _token_from_file(self, request: ApiRequest, relative: str) -> ApiResponse:
        return self._token_from_value(request, self._read(relative))

    def _token_from_value(self, request: ApiRequest, fixture: dict) -> ApiResponse:
        from platform_intelligence.simulator import _query_value

        token = _query_value(request, "continuationToken")
        pages = fixture["pages"]
        index = 0 if token is None else int(str(token).split("-")[-1]) - 1
        return _response(200, pages[index])

    def _odata_from_file(self, request: ApiRequest, relative: str) -> ApiResponse:
        fixture = self._read(relative)
        if "skiptoken=page" in request.url:
            page_number = int(request.url.rsplit("page", 1)[-1])
            return _response(200, fixture["pages"][page_number - 1])
        return _response(200, fixture["pages"][0])
