# Integrated metadata evidence baseline

## Baseline identifier

`kinfield-metadata-acquisition-1`

## Tenant-state version

`kinfield-tenant-state-5`

Earlier tenant-state versions remain loadable. This baseline is not `kinfield-evidence-4`.

## Catalog version

`source-catalog-2`

## Fictional resources

Small tenant, seed `20261229`:

- 3 workspaces
- 13 reports
- 9 semantic models

## Acquisition configuration

Combined demonstration enables Scanner plus both definition capabilities. Definition capabilities remain disabled by default outside explicit enablement.

## Historical observations

The scenario suite demonstrates initial acquisition, unchanged content, changed content, conflicting Scanner and definition observations, inaccessible resources, capability expansion, reconciliation, and recovery.

## Expected outcomes

Combined Core acquisition in the demonstration:

- Reports: discovered 13, eligible 12, attempted 12, complete 11, unauthorized 1, unsupported 1
- Semantic models: discovered 9, eligible 8, attempted 8, complete 7, unauthorized 1, unsupported 1

## Reproduction

```text
python -m platform_intelligence run-de041e-scenarios --output runtime/e
python validation/validate_definition_conformance.py runtime/conformance.json
```

## Evidence references

Sanitized manifest and scenario results are in `docs/engineering/de041e-evidence/`. Unrestricted runtime payloads are not committed.

## Separation from the official analytical baseline

`kinfield-evidence-4` remains the official historical KPI and scoring baseline. The December 15 official platform score remains `71.64272297979521`.
