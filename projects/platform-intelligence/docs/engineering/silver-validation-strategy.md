# Silver validation strategy

Status: proposed DE-06A design for DE-06B through DE-06F.

## Independent validation

Expected results must be established independently of the implementation under test. Contract validation does not establish transformation correctness.

## Categories

- Schema validation
- Key uniqueness
- Referential integrity
- Source-to-Silver reconciliation
- Historical correctness
- Late-arriving evidence
- Identity resolution
- Source conflicts
- Completeness
- Parser correctness
- Relationship resolution
- Activity taxonomy compatibility
- Operational event reconciliation
- Sensitive metadata separation
- Repository sample integrity
- Existing analytical compatibility

## Required historical cases

Design validation for original versus restated August evidence, recovered activity, missing access evidence, missing licensing evidence, changed and unchanged definitions, unchanged payloads with independent observations, historical ownership, historical report bindings, historical endorsements, and historical workspace and capacity assignments.

Do not invent historical source observations that are absent from the current baselines. Where a case requires new synthetic evidence, document a future fixture.

## Fixtures

Use `kinfield-evidence-4` for historical analytical compatibility and `kinfield-metadata-acquisition-1` for structural metadata. Consume actual Bronze evidence through `BronzeEvidenceReader`.

## Test isolation

Use isolated temporary runtime directories. Complete evidence generation before dependent validation. Preserve expected artifacts and hashes.

The intermittent `test_scanner_resume_polls_existing_job` remains an open DE-09 gap.
