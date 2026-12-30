"""Stateful contract-faithful API simulator. Responses are generated from tenant state."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

from platform_intelligence.auth import SimulatedAuthProvider
from platform_intelligence.destinations import FAMILY_AUDIENCES, family_for_host
from platform_intelligence.faults import FailureInjector
from platform_intelligence.models import ApiRequest, ApiResponse
from platform_intelligence.tenant_state import TenantState


def _json(status: int, payload, headers: dict | None = None, request: ApiRequest | None = None) -> ApiResponse:
    if payload is None:
        body = b""
    elif isinstance(payload, (dict, list)):
        body = json.dumps(payload).encode("utf-8")
    elif isinstance(payload, bytes):
        body = payload
    else:
        body = str(payload).encode("utf-8")
    return ApiResponse(
        status_code=status,
        headers=headers or {"Content-Type": "application/json"},
        body=body,
        simulated=True,
        origin="simulated_api",
        correlation_id=request.correlation_id if request else "",
    )


def _error(status: int, code: str, message: str, request: ApiRequest) -> ApiResponse:
    return _json(status, {"error": {"code": code, "message": message}}, request=request)


def _scan_flags(query: dict[str, str]) -> dict[str, bool]:
    """Simulator convention: an omitted flag is treated as disabled. Microsoft omitted-flag defaults are undocumented."""
    flags = {}
    for name, parameter in (
        ("lineage", "lineage"),
        ("datasource_details", "datasourceDetails"),
        ("dataset_schema", "datasetSchema"),
        ("dataset_expressions", "datasetExpressions"),
        ("artifact_users", "getArtifactUsers"),
    ):
        value = str(query.get(parameter, "false")).strip().lower()
        flags[name] = value in {"true", "1"}
    return flags


def _query(request: ApiRequest) -> dict[str, str]:
    values = {key: value for key, value in request.query}
    parsed = parse_qs(urlparse(request.url).query)
    for key, items in parsed.items():
        values.setdefault(key, items[0])
    return {key: value.strip("'") for key, value in values.items()}


def _path(request: ApiRequest) -> str:
    return urlparse(request.url).path


class StatefulSimulator:
    origin = "simulated_api"
    simulated = True
    provider_type = "simulated"

    def __init__(
        self,
        state: TenantState,
        auth: SimulatedAuthProvider | None = None,
        *,
        preview_enabled: set[str] | None = None,
        faults: FailureInjector | None = None,
        require_auth: bool = True,
    ):
        self.state = state
        self.auth = auth or SimulatedAuthProvider()
        self.preview_enabled = set(preview_enabled or ())
        self.faults = faults or FailureInjector(enabled=False)
        self.require_auth = require_auth
        self.calls: list[ApiRequest] = []
        self.scan_jobs: dict[str, dict] = {}
        self._scan_seq = 0
        self._continuation: dict[str, dict] = {}
        self._continuation_seq = 0

    def send(self, request: ApiRequest) -> ApiResponse:
        self.calls.append(request)
        injected = self.faults.apply(request)
        if injected is not None:
            return injected
        family = request.family or family_for_host(urlparse(request.url).hostname or "") or ""
        if not family:
            return _error(404, "NoSimulatedRoute", "The request host is not a simulated Microsoft API host.", request)
        auth_error = self._authenticate(request, family)
        if auth_error is not None:
            return auth_error
        path = _path(request)
        method = request.method.upper()
        handler = self._route(family, method, path)
        if handler is None:
            return _error(404, "NoImplementedRoute", f"No simulator handler is registered for {method} {path}.", request)
        return handler(request)

    def _authenticate(self, request: ApiRequest, family: str) -> ApiResponse | None:
        if not self.require_auth:
            return None
        header = request.header_map().get("Authorization") or request.header_map().get("authorization")
        if not header or not header.startswith("Bearer "):
            return _error(401, "Unauthorized", "An access token is required.", request)
        token = header.split(" ", 1)[1]
        if not token.startswith("sim."):
            return _error(401, "InvalidAuthenticationToken", "The token is not a simulated demonstration token.", request)
        parts = token.split(".")
        token_family = parts[1] if len(parts) > 1 else ""
        if token_family != family:
            return _error(401, "InvalidAudience", "The token audience does not match the requested API family.", request)
        try:
            expires = int(parts[3])
        except (IndexError, ValueError):
            return _error(401, "InvalidAuthenticationToken", "The simulated token is malformed.", request)
        now = int(self.auth.clock.now().timestamp())
        if now >= expires or self.auth.scenario == "expired":
            return _error(401, "TokenExpired", "The access token has expired.", request)
        if family == "powerbi" and not self.auth.tenant_settings.get("Service principals can access read-only admin APIs", False):
            return _error(403, "Forbidden", "The tenant setting for service principal admin API access is disabled.", request)
        if family == "fabric" and not self.auth.tenant_settings.get("Service principals can use Fabric APIs", True):
            return _error(403, "Forbidden", "The tenant setting for service principal Fabric API access is disabled.", request)
        return None

    def _require_permission(self, request: ApiRequest, permission: str) -> ApiResponse | None:
        if permission and permission not in self.auth.permissions:
            return _error(403, "Authorization_RequestDenied", f"The application is missing {permission}.", request)
        return None

    def _route(self, family: str, method: str, path: str):
        routes = [
            ("powerbi", "GET", r"^/v1.0/myorg/admin/workspaces/modified$", self._modified),
            ("powerbi", "POST", r"^/v1.0/myorg/admin/workspaces/getInfo$", self._scan_submit),
            ("powerbi", "GET", r"^/v1.0/myorg/admin/workspaces/scanStatus/([^/]+)$", self._scan_status),
            ("powerbi", "GET", r"^/v1.0/myorg/admin/workspaces/scanResult/([^/]+)$", self._scan_result),
            ("powerbi", "GET", r"^/v1.0/myorg/admin/activityevents$", self._activity),
            ("powerbi", "GET", r"^/v1.0/myorg/admin/capacities$", self._capacities),
            ("powerbi", "GET", r"^/v1.0/myorg/admin/groups/([^/]+)/users$", self._workspace_access),
            ("powerbi", "GET", r"^/v1.0/myorg/admin/groups$", self._admin_groups),
            ("powerbi", "GET", r"^/v1.0/myorg/admin/datasets$", self._admin_datasets),
            ("powerbi", "GET", r"^/v1.0/myorg/admin/reports$", self._admin_reports),
            ("powerbi", "GET", r"^/v1.0/myorg/admin/dataflows$", self._admin_dataflows),
            ("powerbi", "GET", r"^/v1.0/myorg/admin/groups/([^/]+)/unused$", self._unused),
            ("powerbi", "GET", r"^/v1.0/myorg/admin/capacities/refreshables$", self._refreshables),
            ("powerbi", "GET", r"^/v1.0/myorg/groups/([^/]+)/datasets/([^/]+)/refreshes$", self._refresh_history),
            ("powerbi", "GET", r"^/v1.0/myorg/gateways$", self._gateways),
            ("fabric", "GET", r"^/v1/admin/workspaces$", self._fabric_workspaces),
            ("fabric", "GET", r"^/v1/workspaces/([^/]+)/items$", self._fabric_items),
            ("fabric", "GET", r"^/v1/admin/items$", self._fabric_admin_items),
            ("fabric", "POST", r"^/v1/workspaces/([^/]+)/reports/([^/]+)/getDefinition$", self._report_definition),
            ("fabric", "POST", r"^/v1/workspaces/([^/]+)/semanticModels/([^/]+)/getDefinition$", self._semantic_model_definition),
            ("fabric", "GET", r"^/v1/operations/([^/]+)$", self._operation_state),
            ("fabric", "GET", r"^/v1/operations/([^/]+)/result$", self._operation_result),
            ("fabric", "GET", r"^/v1/admin/tenantsettings$", self._tenant_settings),
            ("graph", "GET", r"^/v1.0/users$", self._graph_users),
            ("graph", "GET", r"^/v1.0/users/([^/]+)/licenseDetails$", self._license_details),
            ("graph", "GET", r"^/v1.0/subscribedSkus$", self._skus),
            ("graph", "GET", r"^/v1.0/groups$", self._graph_groups),
            ("graph", "GET", r"^/v1.0/groups/([^/]+)/members$", self._group_members),
            ("graph", "GET", r"^/v1.0/groups/([^/]+)/transitiveMembers$", self._transitive_members),
            ("graph", "GET", r"^/v1.0/servicePrincipals$", self._service_principals),
            ("graph", "GET", r"^/v1.0/directory/deletedItems/microsoft.graph.user$", self._deleted_users),
        ]
        for route_family, route_method, pattern, handler in routes:
            if family == route_family and method == route_method and re.match(pattern, path):
                return lambda request, handler=handler, pattern=pattern: handler(request, re.match(pattern, _path(request)))
        return None

    def _page(self, rows: list, request: ApiRequest, collection_key: str, next_kind: str) -> ApiResponse:
        query = _query(request)
        token = query.get("continuationToken") or query.get("$skiptoken")
        start = 0
        context = {"rows": rows, "key": collection_key, "kind": next_kind, "query": {k: v for k, v in query.items() if k not in {"continuationToken", "$skiptoken"}}}
        if token:
            stored = self._continuation.get(token)
            if stored is None:
                return _error(400, "InvalidContinuationToken", "The continuation token is not valid.", request)
            incoming = {key: value for key, value in query.items() if key not in {"continuationToken", "$skiptoken"}}
            if incoming and stored["query"] != incoming:
                return _error(400, "ContinuationContextMismatch", "The continuation token does not match the original query.", request)
            start = stored["start"]
            rows = stored["rows"]
            collection_key = stored["key"]
            next_kind = stored["kind"]
        size = self.state.page_size
        page = rows[start : start + size]
        payload = {collection_key: page}
        nxt = start + size
        if nxt < len(rows):
            self._continuation_seq += 1
            new_token = f"cont-{self._continuation_seq}"
            self._continuation[new_token] = {"start": nxt, "rows": rows, "key": collection_key, "kind": next_kind, "query": context["query"]}
            if next_kind == "activity":
                payload["continuationToken"] = new_token
                payload["continuationUri"] = f"{request.url.split('?')[0]}?continuationToken={new_token}"
            elif next_kind == "odata":
                payload["@odata.nextLink"] = f"{request.url.split('?')[0]}?$skiptoken={new_token}"
            else:
                payload["continuationToken"] = new_token
                payload["continuationUri"] = None
        else:
            if next_kind == "activity":
                payload["continuationToken"] = None
                payload["continuationUri"] = None
            elif next_kind != "odata":
                payload["continuationToken"] = None
                payload["continuationUri"] = None
        return _json(200, payload, request=request)

    def _modified(self, request: ApiRequest, _match) -> ApiResponse:
        query = _query(request)
        rows = [{"id": item["id"]} for item in self.state.workspaces]
        modified_since = query.get("modifiedSince")
        if modified_since:
            try:
                since = datetime.fromisoformat(modified_since.replace("Z", "+00:00"))
            except ValueError:
                return _error(400, "InvalidRequest", "modifiedSince must be an ISO-8601 timestamp.", request)
            now = datetime.fromisoformat(self.state.simulation_time.replace("Z", "+00:00"))
            delta = now - since
            if delta < timedelta(minutes=30) or delta > timedelta(days=30):
                return _error(400, "InvalidRequest", "modifiedSince must be between 30 minutes and 30 days.", request)
            rows = [{"id": item["id"]} for item in self.state.workspaces if datetime.fromisoformat(item["modifiedDateTime"].replace("Z", "+00:00")) >= since]
        return _json(200, rows, request=request)

    def _scan_submit(self, request: ApiRequest, _match) -> ApiResponse:
        body = request.body or {}
        workspaces = body.get("workspaces")
        if not isinstance(workspaces, list) or not workspaces or len(workspaces) > 100:
            return _error(400, "InvalidRequest", "Scanner submission requires 1 to 100 workspace identifiers.", request)
        known = {item["id"] for item in self.state.workspaces}
        if any(item not in known for item in workspaces):
            return _error(400, "InvalidRequest", "One or more workspace identifiers are unknown.", request)
        self._scan_seq += 1
        scan_id = f"scan-{self.state.seed}-{self._scan_seq}"
        query = _query(request)
        self.scan_jobs[scan_id] = {
            "id": scan_id,
            "workspaces": list(workspaces),
            "status": "NotStarted",
            "polls": 0,
            "failed": False,
            "query": query,
        }
        headers = {"Content-Type": "application/json", "Location": f"/v1.0/myorg/admin/workspaces/scanStatus/{scan_id}"}
        return _json(202, {"id": scan_id}, headers, request)

    def _scan_status(self, request: ApiRequest, match) -> ApiResponse:
        scan_id = match.group(1)
        job = self.scan_jobs.get(scan_id)
        if job is None:
            return _error(404, "ScanNotFound", "The scan identifier is unknown.", request)
        job["polls"] += 1
        if job["failed"] or self.auth.scenario == "scan_failed":
            job["status"] = "Failed" if job["polls"] > 1 else "Running"
        elif job["polls"] == 1:
            job["status"] = "Running"
        else:
            job["status"] = "Succeeded"
        return _json(200, {"id": scan_id, "status": job["status"], "createdDateTime": self.state.simulation_time}, request=request)

    def _scan_result(self, request: ApiRequest, match) -> ApiResponse:
        scan_id = match.group(1)
        job = self.scan_jobs.get(scan_id)
        if job is None:
            return _error(404, "ScanNotFound", "The scan identifier is unknown.", request)
        if job["status"] != "Succeeded":
            return _error(400, "ScanNotReady", "Scan results are available only after the scan succeeds.", request)
        selected = [item for item in self.state.workspaces if item["id"] in job["workspaces"]]
        flags = _scan_flags(job.get("query") or {})
        detailed = bool(self.state.settings.get("Enhance admin APIs responses with detailed metadata"))
        expressions_allowed = detailed and bool(self.state.settings.get("Enhance admin APIs responses with DAX and mashup expressions"))
        workspaces = []
        used_datasources = set()
        for workspace in selected:
            reports = []
            for item in self.state.reports:
                if item["workspaceId"] != workspace["id"]:
                    continue
                report = {key: value for key, value in item.items() if key not in {"workspaceId", "definitionProfile"}}
                if not flags["artifact_users"]:
                    report.pop("users", None)
                reports.append(report)
            datasets = []
            for item in self.state.datasets:
                if item["workspaceId"] != workspace["id"]:
                    continue
                dataset = {key: value for key, value in item.items() if key not in {"workspaceId", "definitionProfile"}}
                if not flags["dataset_schema"] or not detailed:
                    for key in ("tables", "expressions", "roles", "schemaRetrievalError", "schemaMayNotBeUpToDate", "relationships"):
                        dataset.pop(key, None)
                elif not flags["dataset_expressions"] or not expressions_allowed:
                    dataset.pop("expressions", None)
                    tables = []
                    for table in dataset.get("tables") or []:
                        copied = dict(table)
                        copied.pop("source", None)
                        if not flags["dataset_expressions"] or not expressions_allowed:
                            measures = []
                            for measure in copied.get("measures") or []:
                                measure_copy = dict(measure)
                                measure_copy.pop("expression", None)
                                measures.append(measure_copy)
                            copied["measures"] = measures
                        tables.append(copied)
                    if "tables" in dataset:
                        dataset["tables"] = tables
                if not flags["lineage"]:
                    for key in ("upstreamDataflows", "upstreamDatasets", "upstreamDatamarts", "datasourceUsages"):
                        dataset.pop(key, None)
                elif flags["datasource_details"]:
                    for usage in dataset.get("datasourceUsages") or []:
                        if usage.get("datasourceInstanceId"):
                            used_datasources.add(usage["datasourceInstanceId"])
                if not flags["artifact_users"]:
                    dataset.pop("users", None)
                datasets.append(dataset)
            payload = {
                "id": workspace["id"],
                "name": workspace["name"],
                "type": workspace["type"],
                "state": workspace["state"],
                "isOnDedicatedCapacity": workspace.get("isOnDedicatedCapacity"),
                "capacityId": workspace.get("capacityId"),
                "reports": reports,
                "datasets": datasets,
                "dashboards": [item for item in self.state.dashboards if item["workspaceId"] == workspace["id"]],
                "dataflows": [item for item in self.state.dataflows if item["workspaceId"] == workspace["id"]],
            }
            if flags["artifact_users"]:
                payload["users"] = [
                    {
                        "displayName": item.get("identifier"),
                        "identifier": item.get("identifier"),
                        "principalType": item.get("principalType"),
                        "groupUserAccessRight": item.get("groupUserAccessRight"),
                    }
                    for item in self.state.workspace_access
                    if item["workspaceId"] == workspace["id"]
                ]
            workspaces.append(payload)
        result = {"workspaces": workspaces}
        if flags["datasource_details"]:
            result["datasourceInstances"] = list(self.state.datasources)
        return _json(200, result, request=request)

    def _report_for(self, workspace_id: str, report_id: str) -> dict | None:
        for item in self.state.reports:
            if item["id"] == report_id and item["workspaceId"] == workspace_id:
                return item
        return None

    def _report_definition(self, request: ApiRequest, match) -> ApiResponse:
        workspace_id, report_id = match.group(1), match.group(2)
        report = self._report_for(workspace_id, report_id)
        if report is None:
            return _error(404, "ItemNotFound", "The report identifier is unknown.", request)
        profile = report.get("definitionProfile") or {}
        response_kind = profile.get("response", "immediate")
        if response_kind == "unauthorized":
            return _error(403, "InsufficientPermissions", "Read and write permission is required for report definition retrieval.", request)
        if response_kind == "unsupported":
            return _error(400, "OperationNotSupportedForItem", "Operation not supported for requested item.", request)
        requested = _query(request).get("format")
        definition = json.loads(json.dumps(profile.get("definition") or {"definition": {"parts": []}}))
        if requested and definition.get("definition", {}).get("format") and requested != definition["definition"]["format"]:
            return _error(400, "OperationNotSupportedForItem", "The requested definition format is not the stored format.", request)
        if response_kind == "async":
            self._scan_seq += 1
            operation_id = f"op-{self.state.seed}-{self._scan_seq}"
            self.scan_jobs[operation_id] = {
                "id": operation_id,
                "kind": "report_definition",
                "status": "NotStarted",
                "polls": 0,
                "failed": profile.get("operation_failed", False),
                "result": definition,
                "result_failures": int(profile.get("result_failures") or 0),
                "report_id": report_id,
                "workspace_id": workspace_id,
            }
            location = f"https://api.fabric.microsoft.com/v1/operations/{operation_id}"
            if profile.get("untrusted_location"):
                location = f"https://untrusted.example/v1/operations/{operation_id}"
            headers = {
                "Content-Type": "application/json",
                "Location": location,
                "x-ms-operation-id": operation_id,
                "Retry-After": "0",
            }
            return _json(202, None, headers, request)
        return _json(200, definition, request=request)

    def _select_model_definition(self, profile: dict, requested: str | None) -> dict | None:
        if requested is not None and requested not in {"TMDL", "TMSL"}:
            return None
        chosen = requested or "TMDL"
        representations = profile.get("representations") or {}
        if chosen in representations:
            return json.loads(json.dumps(representations[chosen]))
        definition = json.loads(json.dumps(profile.get("definition") or {"definition": {"parts": []}}))
        stored = (definition.get("definition") or {}).get("format")
        if stored == chosen:
            return definition
        return None

    def _dataset_for(self, workspace_id: str, dataset_id: str) -> dict | None:
        for item in self.state.datasets:
            if item["id"] == dataset_id and item["workspaceId"] == workspace_id:
                return item
        return None

    def _semantic_model_definition(self, request: ApiRequest, match) -> ApiResponse:
        workspace_id, semantic_model_id = match.group(1), match.group(2)
        dataset = self._dataset_for(workspace_id, semantic_model_id)
        if dataset is None:
            return _error(404, "ItemNotFound", "The semantic model identifier is unknown.", request)
        profile = dataset.get("definitionProfile") or {}
        response_kind = profile.get("response", "immediate")
        if response_kind == "unauthorized":
            return _error(403, "InsufficientPermissions", "Read and write permission is required for semantic model definition retrieval.", request)
        if response_kind == "unsupported":
            return _error(400, "OperationNotSupportedForItem", "Operation not supported for requested item.", request)
        requested = _query(request).get("format")
        definition = self._select_model_definition(profile, requested)
        if definition is None:
            return _error(400, "OperationNotSupportedForItem", "The requested definition format is not supported for this item.", request)
        if response_kind == "async":
            self._scan_seq += 1
            operation_id = f"op-{self.state.seed}-{self._scan_seq}"
            self.scan_jobs[operation_id] = {
                "id": operation_id,
                "kind": "semantic_model_definition",
                "status": "NotStarted",
                "polls": 0,
                "failed": profile.get("operation_failed", False),
                "result": definition,
                "result_failures": int(profile.get("result_failures") or 0),
                "semantic_model_id": semantic_model_id,
                "workspace_id": workspace_id,
            }
            location = f"https://api.fabric.microsoft.com/v1/operations/{operation_id}"
            if profile.get("untrusted_location"):
                location = f"https://untrusted.example/v1/operations/{operation_id}"
            headers = {
                "Content-Type": "application/json",
                "Location": location,
                "x-ms-operation-id": operation_id,
                "Retry-After": "0",
            }
            return _json(202, None, headers, request)
        return _json(200, definition, request=request)

    def _operation_state(self, request: ApiRequest, match) -> ApiResponse:
        operation_id = match.group(1)
        job = self.scan_jobs.get(operation_id)
        if job is None or job.get("kind") not in {"report_definition", "semantic_model_definition"}:
            return _error(404, "UnknownError", "The operation identifier is unknown.", request)
        job["polls"] += 1
        if job.get("failed"):
            job["status"] = "Failed"
        elif job["polls"] == 1:
            job["status"] = "Running"
        else:
            job["status"] = "Succeeded"
        location = f"https://api.fabric.microsoft.com/v1/operations/{operation_id}"
        if job["status"] == "Succeeded":
            location += "/result"
        headers = {"Content-Type": "application/json", "Location": location, "x-ms-operation-id": operation_id, "Retry-After": "0"}
        return _json(
            200,
            {
                "status": job["status"],
                "createdTimeUtc": self.state.simulation_time,
                "lastUpdatedTimeUtc": self.state.simulation_time,
                "percentComplete": 100 if job["status"] == "Succeeded" else 25,
            },
            headers,
            request,
        )

    def _operation_result(self, request: ApiRequest, match) -> ApiResponse:
        operation_id = match.group(1)
        job = self.scan_jobs.get(operation_id)
        if job is None or job.get("kind") not in {"report_definition", "semantic_model_definition"}:
            return _error(404, "UnknownError", "The operation identifier is unknown.", request)
        if job.get("status") != "Succeeded":
            return _error(400, "UnknownError", "The operation result is not available.", request)
        remaining = int(job.get("result_failures") or 0)
        if remaining:
            job["result_failures"] = remaining - 1
            return _error(500, "UnknownError", "The operation result is temporarily unavailable.", request)
        if job.get("result_expired"):
            return _error(404, "UnknownError", "The operation result is no longer available.", request)
        return _json(200, job["result"], request=request)

    def _activity(self, request: ApiRequest, _match) -> ApiResponse:
        query = _query(request)
        token = query.get("continuationToken")
        if token:
            return self._page([], request, "activityEventEntities", "activity")
        start = query.get("startDateTime")
        end = query.get("endDateTime")
        if not start or not end:
            return _error(400, "InvalidRequest", "startDateTime and endDateTime are required.", request)
        start_day = start[:10]
        end_day = end[:10]
        if start_day != end_day:
            return _error(400, "InvalidRequest", "Activity requests must stay within one UTC day.", request)
        now = datetime.fromisoformat(self.state.simulation_time.replace("Z", "+00:00")).date()
        requested = datetime.fromisoformat(start_day).date()
        if (now - requested).days > 28:
            return _error(400, "InvalidRequest", "Activity history is retained for 28 days.", request)
        rows = [item for item in self.state.activity if item["CreationTime"][:10] == start_day]
        activity_filter = query.get("$filter")
        if activity_filter:
            if "Activity eq" in activity_filter:
                wanted = activity_filter.split("Activity eq", 1)[1].strip().strip("'")
                rows = [item for item in rows if item.get("Activity") == wanted]
            else:
                return _error(400, "InvalidRequest", "The activity filter is not supported.", request)
        return self._page(rows, request, "activityEventEntities", "activity")

    def _capacities(self, request: ApiRequest, _match) -> ApiResponse:
        return _json(200, {"value": self.state.capacities}, request=request)

    def _workspace_access(self, request: ApiRequest, match) -> ApiResponse:
        workspace_id = match.group(1)
        rows = [
            {
                "identifier": item["identifier"],
                "principalType": item["principalType"],
                "groupUserAccessRight": item["groupUserAccessRight"],
            }
            for item in self.state.workspace_access
            if item["workspaceId"] == workspace_id and item["groupUserAccessRight"] != "None"
        ]
        if not any(item["id"] == workspace_id for item in self.state.workspaces):
            return _error(404, "WorkspaceNotFound", "The workspace is unknown.", request)
        return _json(200, {"value": rows}, request=request)

    def _admin_groups(self, request: ApiRequest, _match) -> ApiResponse:
        return self._page(self.state.workspaces, request, "value", "odata")

    def _admin_datasets(self, request: ApiRequest, _match) -> ApiResponse:
        return self._page(self.state.datasets, request, "value", "odata")

    def _admin_reports(self, request: ApiRequest, _match) -> ApiResponse:
        return self._page(self.state.reports, request, "value", "odata")

    def _admin_dataflows(self, request: ApiRequest, _match) -> ApiResponse:
        return self._page(self.state.dataflows, request, "value", "odata")

    def _unused(self, request: ApiRequest, match) -> ApiResponse:
        if "powerbi.admin_unused_artifacts" not in self.preview_enabled:
            return _error(404, "PreviewDisabled", "The optional Preview unused artifacts source is disabled.", request)
        workspace_id = match.group(1)
        rows = [item for item in self.state.unused_artifacts if item["workspaceId"] == workspace_id]
        return _json(200, {"unusedArtifactEntities": rows}, request=request)

    def _refreshables(self, request: ApiRequest, _match) -> ApiResponse:
        query = _query(request)
        if "$top" not in query and "top" not in query:
            return _error(400, "InvalidRequest", "$top is required.", request)
        top = int(query.get("$top") or query.get("top") or "0")
        return _json(200, {"value": self.state.refreshables[:top]}, request=request)

    def _refresh_history(self, request: ApiRequest, match) -> ApiResponse:
        workspace_id, dataset_id = match.group(1), match.group(2)
        access = next((item for item in self.state.workspace_access if item["workspaceId"] == workspace_id and item["principalType"] == "App"), None)
        if access is None or access["groupUserAccessRight"] not in {"Contributor", "Member", "Admin"}:
            return _error(403, "Forbidden", "Refresh history requires dataset write access.", request)
        rows = [item for item in self.state.refreshes if item["datasetId"] == dataset_id]
        return _json(200, {"value": rows[:60]}, request=request)

    def _gateways(self, request: ApiRequest, _match) -> ApiResponse:
        caller = self.auth.application_id
        visible = [item for item in self.state.gateways if caller in item.get("visibleTo", []) or self.state.service_principals[0]["id"] in item.get("visibleTo", [])]
        return _json(200, {"value": [{"id": item["id"], "name": item["name"], "type": item["type"]} for item in visible]}, request=request)

    def _fabric_workspaces(self, request: ApiRequest, _match) -> ApiResponse:
        rows = [{"id": item["id"], "displayName": item["name"], "type": item["type"], "state": item["state"]} for item in self.state.workspaces]
        return self._page(rows, request, "workspaces", "token")

    def _fabric_items(self, request: ApiRequest, match) -> ApiResponse:
        workspace_id = match.group(1)
        access = next((item for item in self.state.workspace_access if item["workspaceId"] == workspace_id and item["principalType"] == "App"), None)
        if access is None or access["groupUserAccessRight"] in {"None", ""}:
            return _error(403, "Forbidden", "Workspace item inventory requires workspace access.", request)
        rows = [item for item in self.state.items if item["workspaceId"] == workspace_id]
        return self._page(rows, request, "value", "token")

    def _fabric_admin_items(self, request: ApiRequest, _match) -> ApiResponse:
        if "fabric.admin_items" not in self.preview_enabled:
            return _error(404, "PreviewDisabled", "The optional Preview Fabric admin items source is disabled.", request)
        return self._page(self.state.items, request, "itemEntities", "token")

    def _tenant_settings(self, request: ApiRequest, _match) -> ApiResponse:
        rows = [{"settingName": key, "enabled": value} for key, value in self.state.settings.items() if isinstance(value, bool)]
        return _json(200, {"tenantSettings": rows}, request=request)

    def _graph_users(self, request: ApiRequest, _match) -> ApiResponse:
        denied = self._require_permission(request, "User.Read.All")
        if denied:
            return denied
        query = _query(request)
        select = query.get("$select", "")
        rows = []
        for user in self.state.users:
            if "assignedLicenses" in select or "licenseAssignmentStates" in select:
                if "assignedLicenses" not in select or "licenseAssignmentStates" not in select:
                    return _error(400, "InvalidRequest", "License assignment acquisition requires $select of assignedLicenses and licenseAssignmentStates.", request)
                rows.append(
                    {
                        "id": user["id"],
                        "assignedLicenses": user["assignedLicenses"],
                        "licenseAssignmentStates": user["licenseAssignmentStates"],
                    }
                )
            else:
                rows.append({key: user[key] for key in ("id", "displayName", "userPrincipalName", "mail", "accountEnabled")})
        return self._page(rows, request, "value", "odata")

    def _license_details(self, request: ApiRequest, _match) -> ApiResponse:
        return _error(403, "UnsupportedUnattended", "licenseDetails is not supported for unattended application acquisition.", request)

    def _skus(self, request: ApiRequest, _match) -> ApiResponse:
        denied = self._require_permission(request, "Organization.Read.All")
        if denied:
            return denied
        return _json(200, {"value": self.state.skus}, request=request)

    def _graph_groups(self, request: ApiRequest, _match) -> ApiResponse:
        denied = self._require_permission(request, "Group.Read.All")
        if denied:
            return denied
        return self._page(self.state.groups, request, "value", "odata")

    def _group_members(self, request: ApiRequest, match) -> ApiResponse:
        denied = self._require_permission(request, "GroupMember.Read.All")
        if denied:
            return denied
        group_id = match.group(1)
        rows = []
        for membership in self.state.memberships:
            if membership["groupId"] != group_id:
                continue
            if membership["memberType"] == "servicePrincipal":
                continue
            if membership["memberType"] == "user":
                user = next(item for item in self.state.users if item["id"] == membership["memberId"])
                rows.append({"@odata.type": "#microsoft.graph.user", "id": user["id"], "displayName": user["displayName"]})
            elif membership["memberType"] == "group":
                group = next(item for item in self.state.groups if item["id"] == membership["memberId"])
                rows.append({"@odata.type": "#microsoft.graph.group", "id": group["id"], "displayName": group["displayName"]})
        return self._page(rows, request, "value", "odata")

    def _transitive_members(self, request: ApiRequest, match) -> ApiResponse:
        denied = self._require_permission(request, "GroupMember.Read.All")
        if denied:
            return denied
        group_id = match.group(1)
        direct = [item for item in self.state.memberships if item["groupId"] == group_id and item["memberType"] != "servicePrincipal"]
        nested_ids = [item["memberId"] for item in direct if item["memberType"] == "group"]
        nested = [item for item in self.state.memberships if item["groupId"] in nested_ids and item["memberType"] == "user"]
        rows = []
        for membership in direct + nested:
            if membership["memberType"] == "user":
                user = next(item for item in self.state.users if item["id"] == membership["memberId"])
                rows.append({"@odata.type": "#microsoft.graph.user", "id": user["id"], "displayName": user["displayName"]})
        return self._page(rows, request, "value", "odata")

    def _service_principals(self, request: ApiRequest, _match) -> ApiResponse:
        denied = self._require_permission(request, "Application.Read.All")
        if denied:
            return denied
        return self._page(self.state.service_principals, request, "value", "odata")

    def _deleted_users(self, request: ApiRequest, _match) -> ApiResponse:
        denied = self._require_permission(request, "User.Read.All")
        if denied:
            return denied
        return _json(200, {"value": []}, request=request)
