"""Shared request, response, and extraction result types."""

from __future__ import annotations

from dataclasses import dataclass, field


SENSITIVE_HEADERS = {"authorization", "proxy-authorization", "cookie", "set-cookie"}
SENSITIVE_QUERY = {"continuationtoken", "continuationuri", "skiptoken", "$skiptoken", "access_token", "token"}


@dataclass(frozen=True)
class ApiRequest:
    method: str
    url: str
    query: tuple[tuple[str, str], ...] = ()
    body: dict | None = None
    source_id: str = ""
    headers: tuple[tuple[str, str], ...] = ()
    family: str = ""
    correlation_id: str = ""
    timeout_seconds: float | None = None
    auth_audience: str = ""
    path: str = ""

    def identity(self) -> str:
        if self.query and "?" not in self.url:
            joined = "&".join(f"{key}={value}" for key, value in self.query)
            return f"{self.method} {self.url}?{joined}"
        return f"{self.method} {self.url}"

    def header_map(self) -> dict[str, str]:
        return {key: value for key, value in self.headers}

    def with_headers(self, extra: dict[str, str]) -> "ApiRequest":
        merged = self.header_map()
        merged.update(extra)
        return ApiRequest(
            method=self.method,
            url=self.url,
            query=self.query,
            body=self.body,
            source_id=self.source_id,
            headers=tuple(merged.items()),
            family=self.family,
            correlation_id=self.correlation_id,
            timeout_seconds=self.timeout_seconds,
            auth_audience=self.auth_audience,
            path=self.path,
        )


@dataclass
class ApiResponse:
    status_code: int
    headers: dict[str, str]
    body: bytes
    simulated: bool = True
    origin: str = "simulator"
    correlation_id: str = ""
    elapsed_ms: float | None = None
    transport_error: str | None = None

    def json_body(self):
        import json

        return json.loads(self.body.decode("utf-8"))


def sanitize_url(url: str, query: tuple[tuple[str, str], ...] = ()) -> str:
    from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

    parts = urlsplit(url)
    pairs = list(parse_qsl(parts.query, keep_blank_values=True))
    pairs.extend(query)
    cleaned = []
    for key, value in pairs:
        cleaned.append((key, "[redacted]" if key.lower() in SENSITIVE_QUERY else value))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(cleaned), parts.fragment))


def attach_request_context(response: "ApiResponse", request: "ApiRequest") -> "ApiResponse":
    response.request_method = request.method
    response.request_url = request.url
    response.request_query = request.query
    response.request_headers = redact_headers(request.header_map())
    response.request_family = request.family
    response.request_audience = request.auth_audience
    response.sanitized_url = sanitize_url(request.url, request.query)
    return response


def request_context_from_response(response) -> dict | None:
    if not getattr(response, "request_method", None):
        return None
    return {
        "method": response.request_method,
        "destination": response.request_url,
        "sanitized_url": getattr(response, "sanitized_url", None),
        "parameters": [{"name": key, "value": "[redacted]" if key.lower() in SENSITIVE_QUERY else value} for key, value in (getattr(response, "request_query", ()) or ())],
        "headers": getattr(response, "request_headers", None),
        "body_reference": None,
        "api_family": getattr(response, "request_family", None),
        "authentication_audience": getattr(response, "request_audience", None),
    }


def redact_headers(headers: dict[str, str]) -> dict[str, str]:
    redacted = {}
    for key, value in headers.items():
        redacted[key] = "[redacted]" if key.lower() in SENSITIVE_HEADERS else value
    return redacted


@dataclass
class StoredArtifact:
    relative_path: str
    sha256: str
    record_count: int | None
    status_code: int
    byte_size: int | None = None


@dataclass
class ExtractionResult:
    status: str
    error_class: str
    error_detail: str
    artifacts: list[StoredArtifact] = field(default_factory=list)
    record_count: int | None = None
    retry_count: int = 0
    throttle_count: int = 0
    page_count: int = 0
    proposed_watermark: str | None = None
    complete: bool = False
    payload_sha256: str = ""
    observation_start: str | None = None
    observation_end: str | None = None
    logical_commit: str = "not_committed"
    extra: dict = field(default_factory=dict)
