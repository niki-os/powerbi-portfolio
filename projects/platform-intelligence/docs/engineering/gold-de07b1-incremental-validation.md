# Gold DE-07B.1 incremental validation

Incremental processing rebuilds assessment partitions. It does not claim row-level incremental processing.

Result: Passed.

- Initial full build: 31.583 seconds
- Unchanged incremental reuse: 10.046 seconds; disposition `unchanged_input_reused_current`
- Changed attribute evidence: 23.702 seconds; disposition `rebuilt_assessment_partitions`
- Changed historical access evidence: 36.166 seconds; disposition `rebuilt_assessment_partitions`
- Late-arriving eligible evidence: 28.913 seconds; disposition `rebuilt_assessment_partitions`
- Changed fixture rule configuration: disposition `rebuilt_assessment_partitions`
- Clean full rebuild: 24.767 seconds
- Fail-closed persistence: True
- Fail-closed promotion: True
- Granularity: `assessment_partition_rebuild`

Table mismatches after documented execution-field normalization:

- Initial: []
- Changed attributes: []
- Changed access: []
- Late evidence: []
- Changed rule: []

Changed rule tests used isolated fixture configuration. The authoritative historical configuration was not changed.

Gold v2 fingerprints Silver inputs, schema and transformation versions, and configuration. A changed business-rule configuration invalidates previously reusable output.
