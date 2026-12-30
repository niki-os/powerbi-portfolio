# Silver completeness and data quality

Status: proposed DE-06A design.

## Completeness levels

Completeness is recorded at source, acquisition run, resource, observation, entity, attribute, relationship, time period, parser output, and transformation output. It is not reduced to one global percentage.

Statuses: complete, complete empty, partial, missing, unknown, unauthorized, restricted, unsupported, disabled, not applicable, not evaluated, parse failure, unresolved reference, conflicting.

A successfully parsed response may still represent incomplete source evidence. A complete source response may still contain unsupported parser constructs.

## Propagation

Bronze completeness is copied onto Silver observations. Silver may add parser and resolution statuses. Silver does not upgrade Bronze incompleteness to complete.

POC 6 showed a complete scanner observation that did not return tables. That is incomplete schema evidence, not an empty model.

## Data quality issues

`data_quality_issue` records issue identifier, domain, table, entity, attribute, rule, severity, observed condition, evidence reference, transformation run, and resolution status.

Validation categories: schema validity, key uniqueness, referential integrity, required values, allowed values, temporal consistency, duplicate detection, source conflicts, invalid references, completeness, parser errors, evidence integrity.

Incomplete attributes do not automatically discard records. Quarantine is reserved for genuinely unusable records and is distinct from valid partial evidence.
