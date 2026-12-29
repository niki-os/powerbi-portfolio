"""Bounded retry for simulator and future HTTP transports."""

from __future__ import annotations

from dataclasses import dataclass

from platform_intelligence.clock import Sleeper
from platform_intelligence.models import ApiRequest, ApiResponse

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class TransportError(Exception):
    """The transport could not produce a response."""


@dataclass
class RetryPolicy:
    max_attempts: int = 3
    base_delay_seconds: float = 0
    max_delay_seconds: float = 30


@dataclass
class SendOutcome:
    response: ApiResponse | None
    attempts: int
    retries: int
    throttles: int
    error_class: str
    error_detail: str


def _delay(attempt: int, response: ApiResponse, policy: RetryPolicy) -> float:
    header = response.headers.get("Retry-After") or response.headers.get("retry-after")
    if header is not None:
        try:
            requested = float(header)
        except ValueError:
            requested = policy.base_delay_seconds
        return min(policy.max_delay_seconds, max(0.0, requested))
    grown = policy.base_delay_seconds * (2 ** max(0, attempt - 1))
    return min(policy.max_delay_seconds, grown)


def send_with_retry(transport, request: ApiRequest, policy: RetryPolicy, sleeper: Sleeper, *, idempotent: bool | None = None) -> SendOutcome:
    throttles = 0
    last_detail = ""
    if idempotent is None:
        idempotent = request.method.upper() in {"GET", "HEAD"}
    for attempt in range(1, policy.max_attempts + 1):
        try:
            response = transport.send(request)
        except TransportError as exc:
            last_detail = str(exc)
            if not idempotent or attempt == policy.max_attempts:
                error_class = "permanent_failure" if not idempotent else "retry_exhausted"
                return SendOutcome(None, attempt, attempt - 1, throttles, error_class, last_detail)
            sleeper.sleep(_delay(attempt, ApiResponse(503, {}, b""), policy))
            continue
        if response.status_code == 429:
            throttles += 1
        if response.status_code < 400:
            return SendOutcome(response, attempt, attempt - 1, throttles, "none", "")
        last_detail = f"HTTP {response.status_code}"
        retryable = response.status_code in RETRYABLE_STATUS
        if response.status_code != 429 and not idempotent:
            retryable = False
        if not retryable:
            return SendOutcome(response, attempt, attempt - 1, throttles, "permanent_failure", last_detail)
        if attempt == policy.max_attempts:
            return SendOutcome(response, attempt, attempt - 1, throttles, "retry_exhausted", last_detail)
        sleeper.sleep(_delay(attempt, response, policy))
    return SendOutcome(None, policy.max_attempts, policy.max_attempts - 1, throttles, "retry_exhausted", last_detail)
