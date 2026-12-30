"""Shared API client. Extractors keep calling send(); the client adds auth and routing."""

from __future__ import annotations

import uuid
from urllib.parse import urlparse

from platform_intelligence.auth import AccessToken, AuthenticationError, AuthenticationProvider
from platform_intelligence.catalog_runtime import CatalogRuntime
from platform_intelligence.destinations import FAMILY_AUDIENCES, DestinationError, family_for_host, validate_continuation_url, validate_destination
from platform_intelligence.models import ApiRequest, ApiResponse, attach_request_context, redact_headers
from platform_intelligence.retry import TransportError


class ApiClient:
    def __init__(
        self,
        transport,
        auth: AuthenticationProvider,
        catalog: CatalogRuntime,
        *,
        allow_loopback: bool = False,
        log=None,
    ):
        self.transport = transport
        self.auth = auth
        self.catalog = catalog
        self.allow_loopback = allow_loopback
        self.log = log
        self.origin = getattr(transport, "origin", "simulated_api")
        self.simulated = getattr(transport, "simulated", True)
        self.calls: list[ApiRequest] = []

    def send(self, request: ApiRequest) -> ApiResponse:
        prepared = self._prepare(request)
        self.calls.append(prepared)
        try:
            response = self.transport.send(prepared)
        except TransportError:
            raise
        if response.status_code == 401 and self._expired(response):
            family = prepared.family
            audience = prepared.auth_audience or FAMILY_AUDIENCES.get(family, "")
            token = self.auth.renew(family, audience)
            retried = prepared.with_headers({"Authorization": f"{token.token_type} {token.token}"})
            response = self.transport.send(retried)
            prepared = retried
        attach_request_context(response, prepared)
        if self.log is not None:
            self.log.event(
                "api_response",
                source_id=prepared.source_id,
                family=prepared.family,
                method=prepared.method,
                endpoint=urlparse(prepared.url).path,
                correlation_id=prepared.correlation_id,
                status_code=response.status_code,
                elapsed_ms=response.elapsed_ms,
                auth_provider=getattr(self.auth, "provider_type", ""),
                transport_provider=getattr(self.transport, "provider_type", ""),
                evidence_origin=response.origin,
                headers=redact_headers(prepared.header_map()),
            )
        return response

    def execute_source(self, source_id: str, *, query: tuple[tuple[str, str], ...] = (), body: dict | None = None, path_params: dict | None = None) -> ApiResponse:
        source = self.catalog.require_eligible(source_id)
        path = source.path.format(**(path_params or {}))
        url = source.base_url.rstrip("/") + path
        request = ApiRequest(
            method=source.method,
            url=url,
            query=query,
            body=body,
            source_id=source.id,
            family=source.family,
            auth_audience=source.token_audience,
            path=path,
        )
        return self.send(request)

    def _prepare(self, request: ApiRequest) -> ApiRequest:
        family = request.family or family_for_host(urlparse(request.url).hostname or "") or ""
        if request.source_id:
            status = self.catalog.eligibility(request.source_id)
            if status != "eligible":
                raise DestinationError(f"Source {request.source_id} is not eligible: {status}")
            source = self.catalog.get(request.source_id)
            family = family or source.family
            audience = source.token_audience
        else:
            audience = request.auth_audience or FAMILY_AUDIENCES.get(family, "")
        if family:
            if "continuationToken=" in request.url or "$skiptoken=" in request.url or "@odata" in request.url:
                validate_continuation_url(request.url, family, allow_loopback=self.allow_loopback)
            else:
                validate_destination(request.url, family, allow_loopback=self.allow_loopback)
        correlation = request.correlation_id or uuid.uuid4().hex
        token = self.auth.acquire(family, audience) if family else None
        headers = request.header_map()
        if token is not None:
            headers["Authorization"] = f"{token.token_type} {token.token}"
        headers.setdefault("x-correlation-id", correlation)
        return ApiRequest(
            method=request.method,
            url=request.url,
            query=request.query,
            body=request.body,
            source_id=request.source_id,
            headers=tuple(headers.items()),
            family=family,
            correlation_id=correlation,
            timeout_seconds=request.timeout_seconds,
            auth_audience=audience,
            path=request.path or urlparse(request.url).path,
        )

    def _expired(self, response: ApiResponse) -> bool:
        try:
            payload = response.json_body()
        except Exception:
            return False
        code = ""
        if isinstance(payload, dict):
            error = payload.get("error") or {}
            if isinstance(error, dict):
                code = str(error.get("code") or "")
        return code in {"TokenExpired", "InvalidAuthenticationTokenExpired"}
