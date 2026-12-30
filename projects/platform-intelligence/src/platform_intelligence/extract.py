"""Source extraction strategies. Connectors differ by pagination and workflow."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from platform_intelligence.bronze import BronzeStore, sha256_bytes
from platform_intelligence.clock import Clock, Sleeper
from platform_intelligence.config import ProjectConfig, SourceSpec
from platform_intelligence.destinations import DestinationError, validate_continuation_url
from platform_intelligence.logbook import ExecutionLog
from platform_intelligence.models import ApiRequest, ExtractionResult, StoredArtifact, request_context_from_response
from platform_intelligence.retry import RetryPolicy, send_with_retry

COLLECTION_KEYS = ("activityEventEntities", "value", "workspaces", "items")


def record_count(payload) -> int | None:
    if isinstance(payload, list):
        return len(payload)
    if isinstance(payload, dict):
        for key in COLLECTION_KEYS:
            value = payload.get(key)
            if isinstance(value, list):
                return len(value)
    return None


def _service_url(source: SourceSpec, **params) -> str:
    path = source.raw["path"].format(**params)
    return source.raw["service"].rstrip("/") + path


def _request(source: SourceSpec, url: str, query: tuple[tuple[str, str], ...] = (), body: dict | None = None) -> ApiRequest:
    return ApiRequest(source.raw.get("method", "GET"), url, query, body, source.id, family=source.family)


def _parse_json(body: bytes):
    return json.loads(body.decode("utf-8"))


def _next_request(source: SourceSpec, current: ApiRequest, payload) -> ApiRequest | None:
    kind = source.raw.get("pagination", "none")
    if not isinstance(payload, dict):
        return None
    if kind == "activity_continuation":
        if payload.get("lastResultSet") is True:
            return None
        uri = payload.get("continuationUri")
        if not uri:
            return None
        try:
            validate_continuation_url(uri, source.family)
        except DestinationError as exc:
            raise DestinationError(str(exc)) from exc
        return ApiRequest("GET", uri, (), None, source.id, family=source.family)
    if kind == "continuation_token":
        token = payload.get("continuationToken")
        if not token:
            return None
        query = tuple((key, value) for key, value in current.query if key != "continuationToken")
        query = query + (("continuationToken", token),)
        base = current.url.split("?", 1)[0]
        return ApiRequest("GET", base, query, None, source.id)
    if kind == "odata_next_link":
        link = payload.get("@odata.nextLink")
        if not link:
            return None
        try:
            validate_continuation_url(link, source.family)
        except DestinationError as exc:
            raise DestinationError(str(exc)) from exc
        return ApiRequest("GET", link, (), None, source.id, family=source.family)
    return None


class ExtractionContext:
    def __init__(self, config: ProjectConfig, store: BronzeStore, log: ExecutionLog, transport, clock: Clock, sleeper: Sleeper, scenario: str, run_id: str):
        self.config = config
        self.store = store
        self.log = log
        self.transport = transport
        self.clock = clock
        self.sleeper = sleeper
        self.scenario = scenario
        self.run_id = run_id
        self.observation_at = getattr(transport, "observation_at", None)
        self.policy = RetryPolicy(
            max_attempts=config.retry.max_attempts,
            base_delay_seconds=config.retry.base_delay_seconds,
            max_delay_seconds=config.retry.max_delay_seconds,
        )


def _persist(ctx: ExtractionContext, source: SourceSpec, period: str, sequence: int, response, payload_for_count) -> StoredArtifact:
    metadata = {
        "source_id": source.id,
        "run_id": ctx.run_id,
        "acquisition_execution_id": ctx.run_id,
        "sequence": sequence,
        "status_code": response.status_code,
        "extracted_at": ctx.clock.now().isoformat(),
        "scenario": ctx.scenario,
        "simulated": bool(getattr(response, "simulated", True)),
        "origin": getattr(ctx.transport, "evidence_origin", getattr(ctx.transport, "origin", getattr(response, "origin", "simulator"))),
        "evidence_origin": getattr(ctx.transport, "evidence_origin", getattr(response, "origin", getattr(ctx.transport, "origin", "simulator"))),
        "correlation_id": getattr(response, "correlation_id", ""),
        "observation_at": ctx.observation_at,
        "evidence_availability_time": ctx.clock.now().isoformat(),
        "request_context": request_context_from_response(response),
        "response_headers": dict(getattr(response, "headers", {}) or {}),
        "duration_ms": getattr(response, "elapsed_ms", None),
    }
    count = record_count(payload_for_count) if payload_for_count is not None else None
    artifact = ctx.store.write_payload(
        source.id,
        period,
        ctx.run_id,
        sequence,
        response.body,
        metadata,
        count,
        response.status_code,
    )
    ctx.log.event(
        "page_persisted",
        source_id=source.id,
        sequence=sequence,
        status_code=response.status_code,
        relative_path=artifact.relative_path,
        sha256=artifact.sha256,
    )
    return artifact


def _fail(status: str, error_class: str, detail: str, artifacts: list[StoredArtifact], retries: int, throttles: int, **extra) -> ExtractionResult:
    bodies_note = extra.pop("payload_sha256", "")
    return ExtractionResult(
        status=status,
        error_class=error_class,
        error_detail=detail,
        artifacts=artifacts,
        record_count=sum(item.record_count or 0 for item in artifacts) if artifacts else 0,
        retry_count=retries,
        throttle_count=throttles,
        page_count=len(artifacts),
        complete=False,
        payload_sha256=bodies_note,
        **extra,
    )


def paginate(ctx: ExtractionContext, source: SourceSpec, period: str, first: ApiRequest, sequence_start: int = 1) -> ExtractionResult:
    request = first
    seen: set[str] = set()
    artifacts: list[StoredArtifact] = []
    bodies: list[bytes] = []
    retries = 0
    throttles = 0
    sequence = sequence_start
    while request is not None:
        key = request.identity()
        if key in seen:
            ctx.log.event("repeated_continuation", source_id=source.id, request=key)
            result = _fail("partial", "repeated_continuation", "The continuation target repeated.", artifacts, retries, throttles)
            result.payload_sha256 = sha256_bytes(b"".join(bodies))
            return result
        seen.add(key)
        ctx.log.event("request", source_id=source.id, request=key)
        outcome = send_with_retry(ctx.transport, request, ctx.policy, ctx.sleeper)
        retries += outcome.retries
        throttles += outcome.throttles
        if outcome.throttles:
            ctx.log.event("throttled", source_id=source.id, throttles=outcome.throttles, simulated=True)
        if outcome.response is None or outcome.error_class != "none":
            ctx.log.event("request_failed", source_id=source.id, error_class=outcome.error_class, detail=outcome.error_detail)
            if outcome.response is not None:
                artifacts.append(_persist(ctx, source, period, sequence, outcome.response, None))
            status = "partial" if artifacts else "failed"
            result = _fail(status, outcome.error_class, outcome.error_detail, artifacts, retries, throttles)
            result.payload_sha256 = sha256_bytes(b"".join(bodies))
            return result
        try:
            payload = _parse_json(outcome.response.body)
        except json.JSONDecodeError:
            artifacts.append(_persist(ctx, source, period, sequence, outcome.response, None))
            ctx.log.event("invalid_response", source_id=source.id)
            result = _fail("failed", "invalid_response", "The response was not valid JSON.", artifacts, retries, throttles)
            result.payload_sha256 = sha256_bytes(b"".join(bodies))
            return result
        artifact = _persist(ctx, source, period, sequence, outcome.response, payload)
        artifacts.append(artifact)
        bodies.append(outcome.response.body)
        sequence += 1
        try:
            request = _next_request(source, request, payload)
        except DestinationError as exc:
            result = _fail("failed", "untrusted_continuation", str(exc), artifacts, retries, throttles)
            result.payload_sha256 = sha256_bytes(b"".join(bodies))
            return result
    total = sum(item.record_count or 0 for item in artifacts)
    empty = total == 0
    return ExtractionResult(
        status="empty" if empty else "succeeded",
        error_class="none",
        error_detail="",
        artifacts=artifacts,
        record_count=total,
        retry_count=retries,
        throttle_count=throttles,
        page_count=len(artifacts),
        complete=True,
        payload_sha256=sha256_bytes(b"".join(bodies)),
    )


def _parameters(source: SourceSpec) -> dict:
    raw = source.raw.get("parameters", {})
    return dict(raw) if isinstance(raw, dict) else {}


def _window_period(window: tuple[date, date] | None, default: str = "snapshot") -> str:
    if not window:
        return default
    return f"{window[0].isoformat()}_{window[1].isoformat()}"


def run_snapshot(ctx: ExtractionContext, source: SourceSpec, window: tuple[date, date] | None) -> ExtractionResult:
    params = _parameters(source)
    url = _service_url(source, **params)
    query = tuple((key, str(value)) for key, value in source.raw.get("query", {}).items())
    period = _window_period(window)
    result = paginate(ctx, source, period, _request(source, url, query))
    if window:
        result.observation_start = window[0].isoformat()
        result.observation_end = window[1].isoformat()
    result.extra["period"] = period
    result.extra["observation_at"] = ctx.observation_at
    if result.complete:
        result.proposed_watermark = ctx.clock.now().isoformat()
    return result


def _daterange(start: date, end: date):
    day = start
    while day <= end:
        yield day
        day += timedelta(days=1)


def run_incremental(ctx: ExtractionContext, source: SourceSpec, window: tuple[date, date], watermark: str | None) -> ExtractionResult:
    start, end = window
    if watermark:
        previous = date.fromisoformat(watermark[:10])
        overlap_start = previous - timedelta(days=max(0, ctx.config.overlap_days - 1))
        if overlap_start < start and (start - previous).days <= ctx.config.overlap_days:
            start = min(start, previous)
        elif previous >= start and previous <= end:
            start = min(start, previous)
    artifacts: list[StoredArtifact] = []
    retries = 0
    throttles = 0
    digests: list[str] = []
    sequence = 1
    period = f"{window[0].isoformat()}_{window[1].isoformat()}"
    for day in _daterange(start, end):
        query = (
            ("startDateTime", f"'{day.isoformat()}T00:00:00Z'"),
            ("endDateTime", f"'{day.isoformat()}T23:59:59Z'"),
        )
        url = _service_url(source, **_parameters(source))
        day_result = paginate(ctx, source, period, _request(source, url, query), sequence)
        artifacts.extend(day_result.artifacts)
        retries += day_result.retry_count
        throttles += day_result.throttle_count
        digests.append(day_result.payload_sha256)
        sequence += max(1, day_result.page_count)
        if not day_result.complete:
            return ExtractionResult(
                status="partial" if artifacts else "failed",
                error_class=day_result.error_class,
                error_detail=day_result.error_detail,
                artifacts=artifacts,
                record_count=sum(item.record_count or 0 for item in artifacts),
                retry_count=retries,
                throttle_count=throttles,
                page_count=len(artifacts),
                proposed_watermark=None,
                complete=False,
                payload_sha256=sha256_bytes("|".join(digests).encode("utf-8")),
                observation_start=window[0].isoformat(),
                observation_end=window[1].isoformat(),
            )
    total = sum(item.record_count or 0 for item in artifacts)
    return ExtractionResult(
        status="empty" if total == 0 else "succeeded",
        error_class="none",
        error_detail="",
        artifacts=artifacts,
        record_count=total,
        retry_count=retries,
        throttle_count=throttles,
        page_count=len(artifacts),
        proposed_watermark=end.isoformat(),
        complete=True,
        payload_sha256=sha256_bytes("|".join(digests).encode("utf-8")),
        observation_start=window[0].isoformat(),
        observation_end=window[1].isoformat(),
    )


def _ids_from_modified(body: bytes) -> list[str]:
    payload = _parse_json(body)
    if isinstance(payload, list):
        return [item["id"] for item in payload if isinstance(item, dict) and "id" in item]
    if isinstance(payload, dict):
        rows = payload.get("value", payload.get("workspaces", []))
        return [item["id"] for item in rows if isinstance(item, dict) and "id" in item]
    return []


def run_scanner(ctx: ExtractionContext, source: SourceSpec, window: tuple[date, date] | None) -> ExtractionResult:
    """Modified-workspace discovery, scan submit, status poll, then result."""
    period = _window_period(window)
    discovery = SourceSpec(
        id=source.id,
        family=source.family,
        classification=source.classification,
        strategy="snapshot_paginated",
        raw={
            **source.raw,
            "method": "GET",
            "path": "/v1.0/myorg/admin/workspaces/modified",
            "pagination": "none",
        },
    )
    modified = paginate(ctx, discovery, period, _request(discovery, _service_url(discovery)))
    if not modified.complete or not modified.artifacts:
        return modified
    try:
        workspace_ids = _ids_from_modified(ctx.store.bronze_root.joinpath(*Path(modified.artifacts[-1].relative_path).parts[1:]).read_bytes())
    except (OSError, json.JSONDecodeError, KeyError) as exc:
        return _fail("failed", "invalid_response", f"Modified workspace payload could not be read: {exc}", modified.artifacts, modified.retry_count, modified.throttle_count)
    if not workspace_ids:
        result = modified
        result.status = "empty"
        result.proposed_watermark = ctx.clock.now().isoformat()
        return result
    artifacts = list(modified.artifacts)
    retries = modified.retry_count
    throttles = modified.throttle_count
    bodies = [ctx.store.bronze_root.joinpath(*Path(item.relative_path).parts[1:]).read_bytes() for item in artifacts]
    sequence = len(artifacts) + 1
    submit_url = source.raw["service"].rstrip("/") + "/v1.0/myorg/admin/workspaces/getInfo"
    query = tuple((key, str(value)) for key, value in source.raw.get("scan_query", {}).items())
    for offset in range(0, len(workspace_ids), 100):
        batch = workspace_ids[offset : offset + 100]
        submit = ApiRequest("POST", submit_url, query, {"workspaces": batch}, source.id, family=source.family)
        outcome = send_with_retry(ctx.transport, submit, ctx.policy, ctx.sleeper, idempotent=False)
        retries += outcome.retries
        throttles += outcome.throttles
        if outcome.response is None or outcome.error_class != "none" or outcome.response.status_code != 202:
            detail = outcome.error_detail or f"HTTP {getattr(outcome.response, 'status_code', 'none')}"
            if outcome.response is not None:
                artifacts.append(_persist(ctx, source, period, sequence, outcome.response, None))
            return _fail("partial", outcome.error_class if outcome.error_class != "none" else "permanent_failure", detail, artifacts, retries, throttles)
        try:
            submitted = outcome.response.json_body()
            scan_id = submitted["id"]
        except (json.JSONDecodeError, KeyError, TypeError):
            artifacts.append(_persist(ctx, source, period, sequence, outcome.response, None))
            return _fail("failed", "invalid_response", "Scan submission did not include an id.", artifacts, retries, throttles)
        artifacts.append(_persist(ctx, source, period, sequence, outcome.response, submitted))
        bodies.append(outcome.response.body)
        sequence += 1
        final_status = None
        for poll in range(ctx.config.max_polls):
            if poll:
                ctx.sleeper.sleep(ctx.config.poll_interval_seconds)
            status_url = f"{source.raw['service'].rstrip('/')}/v1.0/myorg/admin/workspaces/scanStatus/{scan_id}"
            ctx.log.event("scan_poll", source_id=source.id, scan_id=scan_id, poll=poll + 1)
            polled = send_with_retry(ctx.transport, ApiRequest("GET", status_url, (), None, source.id, family=source.family), ctx.policy, ctx.sleeper)
            retries += polled.retries
            throttles += polled.throttles
            if polled.response is None or polled.error_class != "none":
                return _fail("partial", polled.error_class, polled.error_detail, artifacts, retries, throttles)
            try:
                status_payload = polled.response.json_body()
                final_status = status_payload.get("status")
            except json.JSONDecodeError:
                artifacts.append(_persist(ctx, source, period, sequence, polled.response, None))
                return _fail("failed", "invalid_response", "Scan status was not valid JSON.", artifacts, retries, throttles)
            artifacts.append(_persist(ctx, source, period, sequence, polled.response, status_payload))
            bodies.append(polled.response.body)
            sequence += 1
            if final_status == "Succeeded":
                break
            if final_status in {"NotStarted", "Running"}:
                continue
            return _fail("failed", "permanent_failure", f"Scan status {final_status}.", artifacts, retries, throttles)
        else:
            return _fail("failed", "async_timeout", "Scan polling reached max_polls before Succeeded.", artifacts, retries, throttles)
        result_url = f"{source.raw['service'].rstrip('/')}/v1.0/myorg/admin/workspaces/scanResult/{scan_id}"
        fetched = send_with_retry(ctx.transport, ApiRequest("GET", result_url, (), None, source.id, family=source.family), ctx.policy, ctx.sleeper)
        retries += fetched.retries
        throttles += fetched.throttles
        if fetched.response is None or fetched.error_class != "none":
            return _fail("partial", fetched.error_class, fetched.error_detail, artifacts, retries, throttles)
        try:
            result_payload = fetched.response.json_body()
        except json.JSONDecodeError:
            artifacts.append(_persist(ctx, source, period, sequence, fetched.response, None))
            return _fail("failed", "invalid_response", "Scan result was not valid JSON.", artifacts, retries, throttles)
        artifacts.append(_persist(ctx, source, period, sequence, fetched.response, result_payload))
        bodies.append(fetched.response.body)
        sequence += 1
    total = sum(item.record_count or 0 for item in artifacts)
    return ExtractionResult(
        status="succeeded",
        error_class="none",
        error_detail="",
        artifacts=artifacts,
        record_count=total,
        retry_count=retries,
        throttle_count=throttles,
        page_count=len(artifacts),
        proposed_watermark=ctx.clock.now().isoformat(),
        complete=True,
        payload_sha256=sha256_bytes(b"".join(bodies)),
        observation_start=window[0].isoformat() if window else None,
        observation_end=window[1].isoformat() if window else None,
    )

