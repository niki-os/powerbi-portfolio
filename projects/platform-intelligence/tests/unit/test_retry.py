from platform_intelligence.clock import RecordingSleeper
from platform_intelligence.models import ApiRequest, ApiResponse
from platform_intelligence.retry import RetryPolicy, TransportError, send_with_retry


class ScriptedTransport:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = 0

    def send(self, request):
        self.calls += 1
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def _ok():
    return ApiResponse(200, {}, b'{"value":[]}', simulated=True)


def test_recovers_from_throttling_and_honors_retry_after():
    transport = ScriptedTransport([ApiResponse(429, {"Retry-After": "7"}, b"{}", simulated=True), _ok()])
    sleeper = RecordingSleeper()
    outcome = send_with_retry(transport, ApiRequest("GET", "https://example.test/a"), RetryPolicy(3, 1, 30), sleeper)
    assert outcome.error_class == "none"
    assert outcome.throttles == 1
    assert outcome.retries == 1
    assert sleeper.delays == [7]


def test_retry_after_is_capped():
    transport = ScriptedTransport([ApiResponse(429, {"Retry-After": "90"}, b"{}", simulated=True), _ok()])
    sleeper = RecordingSleeper()
    send_with_retry(transport, ApiRequest("GET", "https://example.test/a"), RetryPolicy(3, 0, 30), sleeper)
    assert sleeper.delays == [30]


def test_recovers_from_transient_server_error():
    transport = ScriptedTransport([ApiResponse(500, {}, b"{}", simulated=True), _ok()])
    outcome = send_with_retry(transport, ApiRequest("GET", "https://example.test/a"), RetryPolicy(3, 0, 30), RecordingSleeper())
    assert outcome.error_class == "none"
    assert outcome.retries == 1


def test_retry_exhaustion():
    transport = ScriptedTransport([ApiResponse(503, {}, b"{}", simulated=True) for _ in range(3)])
    outcome = send_with_retry(transport, ApiRequest("GET", "https://example.test/a"), RetryPolicy(3, 0, 30), RecordingSleeper())
    assert outcome.error_class == "retry_exhausted"
    assert outcome.retries == 2
    assert transport.calls == 3


def test_permanent_failure_is_not_retried():
    transport = ScriptedTransport([ApiResponse(404, {}, b"{}", simulated=True), _ok()])
    outcome = send_with_retry(transport, ApiRequest("GET", "https://example.test/a"), RetryPolicy(3, 0, 30), RecordingSleeper())
    assert outcome.error_class == "permanent_failure"
    assert transport.calls == 1


def test_transport_exception_is_retried():
    transport = ScriptedTransport([TransportError("socket"), _ok()])
    outcome = send_with_retry(transport, ApiRequest("GET", "https://example.test/a"), RetryPolicy(2, 0, 30), RecordingSleeper())
    assert outcome.error_class == "none"
    assert outcome.retries == 1
