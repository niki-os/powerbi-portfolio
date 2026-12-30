# Report definition security

Report definitions can contain business logic, field names, filter values, URLs, and other sensitive configuration.

## Logging and summaries

Ordinary logs redact authorization headers, tokens, definition bodies, parts, and payloads. Exception messages for decode or parse failures do not include payload content. Run summaries record identifiers, statuses, and counts.

## Untrusted parts

Definition part paths are untrusted. Absolute, UNC, drive-qualified, and parent-directory paths are rejected for inspection writes. Inspection cannot write outside the designated location. Definition content is not executed, and external resources are not loaded.

## Storage

Original definitions are stored under the runtime Bronze directory. `runtime/` is Git-ignored. Git exclusion is not an enterprise access-control mechanism. Local filesystem permissions remain an operator responsibility.

## Remaining enterprise requirements

Live tenant permission design, restricted evidence stores, and production secret scanning are not validated in this phase. Write permission required by Get Report Definition is not used to modify reports.
