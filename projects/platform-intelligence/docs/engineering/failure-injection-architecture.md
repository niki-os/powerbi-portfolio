# Failure injection architecture

Failure injection is isolated to demonstration transports. Enterprise mode does not load demonstration fault rules.

## Supported scenarios

The injector can emit or raise:

- HTTP 429 with `Retry-After`
- HTTP 500 or 503
- HTTP 401 or 403
- connection failure
- timeout
- invalid response body
- missing required attribute
- invalid continuation, through simulator validation
- scanner failure, through simulator job state
- unavailable optional Preview endpoint, when the source is disabled

Rules can match source identifier, family, method, path fragment, resource, request sequence, and one-time or persistent behavior.

## Distinctions

Documented Microsoft error shapes, generic transport failures, and deliberately malformed defensive-test payloads are separate. DE-03 validates representative scenarios. The full DE-09 campaign is deferred.

## Retry interaction

A one-time 429 with `Retry-After: 0` is retried by the existing bounded policy. Scanner POST is not retried after HTTP 500, because the original submission may have succeeded.
