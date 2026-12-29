"""Deterministic failure injection for demonstration transports."""

from __future__ import annotations

from dataclasses import dataclass, field

from platform_intelligence.models import ApiRequest, ApiResponse
from platform_intelligence.retry import TransportError


@dataclass
class FaultRule:
    source_id: str = ""
    family: str = ""
    path_contains: str = ""
    method: str = ""
    sequence: int | None = None
    resource: str = ""
    after_attempts: int | None = None
    once: bool = False
    kind: str = "http_500"
    status_code: int = 500
    retry_after: str | None = None
    body: bytes = b'{"error":{"code":"Injected"}}'


@dataclass
class FailureInjector:
    rules: list[FaultRule] = field(default_factory=list)
    enabled: bool = True
    _hits: dict[int, int] = field(default_factory=dict)
    _attempts: int = 0

    def apply(self, request: ApiRequest) -> ApiResponse | None:
        if not self.enabled:
            return None
        self._attempts += 1
        for index, rule in enumerate(self.rules):
            if not self._matches(rule, request):
                continue
            hits = self._hits.get(index, 0)
            if rule.once and hits:
                continue
            if rule.after_attempts is not None and self._attempts <= rule.after_attempts:
                continue
            self._hits[index] = hits + 1
            return self._response(rule, request)
        return None

    def _matches(self, rule: FaultRule, request: ApiRequest) -> bool:
        if rule.source_id and rule.source_id != request.source_id:
            return False
        if rule.family and rule.family != request.family:
            return False
        if rule.method and rule.method != request.method:
            return False
        if rule.path_contains and rule.path_contains not in request.url:
            return False
        if rule.resource and rule.resource not in request.url:
            return False
        if rule.sequence is not None and rule.sequence != self._attempts:
            return False
        return True

    def _response(self, rule: FaultRule, request: ApiRequest) -> ApiResponse:
        if rule.kind == "connection":
            raise TransportError("Injected connection failure.")
        if rule.kind == "timeout":
            raise TransportError("Injected request timeout.")
        headers = {}
        if rule.retry_after is not None:
            headers["Retry-After"] = rule.retry_after
        body = rule.body
        if rule.kind == "invalid_body":
            body = b"{"
        if rule.kind == "missing_attribute":
            body = b'{"value":[{}]}'
        status = {
            "http_429": 429,
            "http_500": 500,
            "http_503": 503,
            "http_401": 401,
            "http_403": 403,
            "invalid_body": 200,
            "missing_attribute": 200,
            "invalid_continuation": 400,
        }.get(rule.kind, rule.status_code)
        return ApiResponse(status, headers, body, simulated=True, origin="simulated_api", correlation_id=request.correlation_id)
