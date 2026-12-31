# Silver structural completeness and provenance

## Completeness layers

Definition acquisition completeness, native part completeness, parser execution status, parser construct coverage, and standardized structural coverage are recorded separately.

A complete acquisition with an unknown native part is parsed as `partial`. A complete status payload without native parts is `incomplete`. Unauthorized acquisition remains `unauthorized`.

## Quality

Parser failures, unsupported constructs, and unresolved relationship endpoints produce structured quality or completeness records. Valid partial structural rows are retained.

## Provenance

Every structural observation carries `source_observation_id`, `lineage_id`, and evidence availability. Original definition fingerprints are stored on definition observation rows. Parser-derived fingerprints do not replace original evidence fingerprints. Bronze `source_observation_time` is retained in a local timing sidecar used by current-state exploration. Approved observation schemas were not changed.

## Restricted metadata

`model_expression`, `model_data_source`, and `semantic_model_definition_observation` are written to `current/restricted/`. Ordinary measure views expose `has_expression` and omit expression text. Repository publication excludes restricted tables and records that disposition in the table index.

Physical separation is a local control. It is not enterprise authorization.
