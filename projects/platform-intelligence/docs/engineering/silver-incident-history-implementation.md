# Silver incident history implementation

## Structures

- `incident`: one canonical incident identity.
- `incident_observation`: one incident state observation.

Completeness records describe evidence availability for the incident identifier. They do not store status, severity, or resolution.

## Preserved attributes

Native and canonical incident identity, observation identity, native and normalized severity, native and normalized status, opened time, resolved time, reopened state, affected resource, category, source-reported impact, source observation, effective time, evidence availability, completeness, and provenance.

## Integration walkthrough

`INC-INT-1` was observed open with severity 2, later resolved with severity 1, then reopened. `INC-INT-2` retained unknown status. Duplicate resolved payloads remain independently identifiable observations.

Historical reconstruction uses `incident_observation`. Incident frequency and scoring critical conditions were not calculated.

## Historical population

`kinfield-evidence-4` produced 20 incident identities and 20 incident observations.
