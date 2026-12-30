# Bronze to Silver input contract

Silver should consume Bronze through `BronzeEvidenceReader`.

## Reader operations

- `enumerate` lists sanitized observations for a selection.
- `get_observation` returns one sanitized observation.
- `get_payload` returns original bytes for an observation that has a payload.
- `verify` checks payload integrity.

Silver does not need content-addressed paths or local filenames.

## What the reader provides

- Source and resource identity
- Observation and evidence availability timing
- Completeness
- Evidence origin
- Native definition format and definition fingerprint
- Source contract and catalog version when recorded
- Historical and conflicting observations
- Supplementary and telemetry origins
- Payload integrity status
- Observation identifiers for downstream lineage

A missing payload is not interpreted as an empty result. Completeness is an explicit observation field.

## Downstream responsibilities

DE-06 remains responsible for Silver tables, parsers, source authority, entity normalization, activity taxonomy, and KPI calculations.

Bronze supplies evidence selection and provenance. It does not decide which conflicting source is authoritative.

XMLA remains optional future enrichment. Silver should accept additional runtime observations later without requiring XMLA connectivity now.
