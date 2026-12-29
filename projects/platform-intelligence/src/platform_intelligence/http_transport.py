"""Enterprise HTTP transport. Demonstration mode must not construct this against Microsoft hosts."""

from __future__ import annotations

import json
import time
from urllib.parse import urlencode, urlparse, urlunparse

from platform_intelligence.destinations import LOOPBACK_HOSTS, DestinationError, validate_destination
from platform_intelligence.models import ApiRequest, ApiResponse
from platform_intelligence.retry import TransportError


class HttpTransportError(TransportError):
    def __init__(self, category: str, detail: str):
        super().__init__(detail)
        self.category = category
        self.detail = detail


class HttpTransport:
    origin = "enterprise_http"
    simulated = False
    provider_type = "http"

    def __init__(
        self,
        *,
        timeout_seconds: float = 30.0,
        connect_timeout_seconds: float = 10.0,
        verify_tls: bool = True,
        allow_loopback: bool = False,
        follow_redirects: bool = False,
        client=None,
    ):
        if verify_tls is False:
            raise ValueError("TLS certificate verification cannot be disabled.")
        self.timeout_seconds = timeout_seconds
        self.connect_timeout_seconds = connect_timeout_seconds
        self.verify_tls = True
        self.allow_loopback = allow_loopback
        self.follow_redirects = follow_redirects
        self._client = client
        self.calls: list[ApiRequest] = []

    def _ensure_client(self):
        if self._client is not None:
            return self._client
        try:
            import httpx
        except ImportError as exc:
            raise HttpTransportError("configuration", "httpx is required for enterprise HTTP transport.") from exc
        timeout = httpx.Timeout(self.timeout_seconds, connect=self.connect_timeout_seconds)
        self._client = httpx.Client(verify=True, follow_redirects=self.follow_redirects, timeout=timeout)
        return self._client

    def send(self, request: ApiRequest) -> ApiResponse:
        self.calls.append(request)
        family = request.family or _family_from_url(request.url)
        try:
            validate_destination(request.url, family, allow_loopback=self.allow_loopback)
        except DestinationError as exc:
            raise HttpTransportError("destination", str(exc)) from exc
        url = _with_query(request.url, request.query)
        headers = request.header_map()
        body = None
        if request.body is not None:
            body = json.dumps(request.body).encode("utf-8")
            headers.setdefault("Content-Type", "application/json")
        started = time.perf_counter()
        try:
            client = self._ensure_client()
            response = client.request(request.method, url, headers=headers, content=body)
        except Exception as exc:
            raise _classify(exc) from exc
        elapsed = (time.perf_counter() - started) * 1000
        header_map = {key: value for key, value in response.headers.items()}
        return ApiResponse(
            status_code=response.status_code,
            headers=header_map,
            body=response.content,
            simulated=False,
            origin="enterprise_http",
            correlation_id=request.correlation_id,
            elapsed_ms=elapsed,
        )

    def close(self) -> None:
        if self._client is not None and hasattr(self._client, "close"):
            self._client.close()


def _family_from_url(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    if host in LOOPBACK_HOSTS:
        return "powerbi"
    mapping = {
        "api.powerbi.com": "powerbi",
        "api.fabric.microsoft.com": "fabric",
        "graph.microsoft.com": "graph",
    }
    return mapping.get(host, "")


def _with_query(url: str, query: tuple[tuple[str, str], ...]) -> str:
    if not query:
        return url
    parsed = urlparse(url)
    extra = urlencode(list(query))
    combined = f"{parsed.query}&{extra}" if parsed.query else extra
    return urlunparse(parsed._replace(query=combined))


def _classify(exc: Exception) -> HttpTransportError:
    name = type(exc).__name__.lower()
    text = str(exc).lower()
    if "timeout" in name or "timeout" in text:
        return HttpTransportError("timeout", "The HTTP request timed out.")
    if "ssl" in name or "tls" in name or "certificate" in text:
        return HttpTransportError("tls", "TLS verification or handshake failed.")
    if "connect" in name or "name or service not known" in text or "getaddrinfo" in text:
        return HttpTransportError("connection", "The HTTP connection failed.")
    return HttpTransportError("network", "The HTTP transport failed.")
