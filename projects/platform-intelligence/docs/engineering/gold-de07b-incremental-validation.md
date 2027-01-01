# Gold DE-07B incremental validation

DE-07B incremental processing rebuilds entire assessment partitions. It does not claim row-level incremental updates.

Initial full build: 40.462 seconds.

Initial incremental build: 42.891 seconds.

Repeated unchanged input: 17.876 seconds, disposition `unchanged_input_reused_current`.

Changed input: 26.712 seconds, disposition `rebuilt_assessment_partitions`.

Incremental versus full mismatches: none.

Changed-input incremental versus full mismatches: none.

Failed output promotion preserved previous current output: True.

Normalized execution-specific fields: `gold_run_id`, `started_at`, `completed_at`, `elapsed_seconds`, and `mode`.
