"""Shared request, response, and extraction result types."""

from __future__ import annotations

from dataclasses import dataclass, field


SENSITIVE_HEADERS = {"authorization", "proxy-authorization", "cookie", "set-cookie"}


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
