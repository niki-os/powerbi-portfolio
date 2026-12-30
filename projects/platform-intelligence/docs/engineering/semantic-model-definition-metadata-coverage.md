# Semantic model definition metadata coverage

This document records what DE-04.1D acquired and independently inspected. It is not a production TMDL or TMSL parser and not Silver standardization.

## Supported definitions

- TMDL multi-part definitions
- TMSL `model.bim` definitions
- Required `definition.pbism`

## Independently inspected attributes

From acquired fictional evidence:

- Definition format and part paths
- Tables, including hidden tables
- Data columns and calculated columns
- Measures, display folders, and dynamic format strings
- Calculated table partition expressions
- Relationships, including inactive relationships and cardinality
- Hierarchies
- Partitions and shared M expressions
- Calculation groups and calculation items
- Role definitions, RLS expressions, and `metadataPermission`

## TMDL and TMSL differences

TMDL is multi-file text. TMSL is a JSON database document. The fixtures were authored independently. Ingestion does not convert one format into the other.

## Scanner overlap

Scanner already returns some table, column, measure, and role metadata. Definition observations are stored separately. Scanner metadata is not overwritten. Conflicting descriptions are preserved and reported by validation.

## Report associations

Report definitions reference model objects such as `Sales[Revenue]`. Validation matches those references to acquired model definitions by stable workspace and model identifiers. This matching is validation-only.

## Unavailable attributes

Model definitions do not provide actual memory, VertiPaq statistics, column cardinality measurements, query performance, field consumption, refresh history, partition processing status, effective security, runtime calculation dependencies, model data, or credentials.

## Uncertain attributes

- Whether an omitted format always returns TMDL for a TMSL-stored model
- Whether `isActive: false` and `metadataPermission` are accepted exactly as authored in every TMDL compatibility level
- Perspective files were not included in the fictional fixtures
- Full TMDL or TMSL schema validation was not available without XMLA or official local compilers

## Future parsing

Silver will need object identity, rename handling, format-aware parsing, and attribute-level source authority. Those parsers are not implemented in this phase.
