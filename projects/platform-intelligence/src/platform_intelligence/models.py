"""Shared request, response, and extraction result types."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ApiRequest:
    method: str
    url: str
    query: tuple[tuple[str, str], ...] = ()
    body: dict | None = None
    source_id: str = ""

    def identity(self) -> str:
        if self.query and "?" not in self.url:
            joined = "&".join(f"{key}={value}" for key, value in self.query)
            return f"{self.method} {self.url}?{joined}"
        return f"{self.method} {self.url}"


@dataclass
class ApiResponse:
    status_code: int
    headers: dict[str, str]
    body: bytes
    simulated: bool = True

    def json_body(self):
        import json

        return json.loads(self.body.decode("utf-8"))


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
