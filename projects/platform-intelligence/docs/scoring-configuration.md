# Scoring configuration

`config/scoring/kinfield-score-1.json` is the official demonstration scoring policy, effective 30 June 2026.

The file defines the configuration identifier, version, six subjects, 22 KPIs, relative weights, directions, curve points, special-case targets, grade boundaries, and critical-condition thresholds. Python reads those values. Scoring thresholds are not scattered through calculation code.

Ratio curve points are fractions. Percentage language in the methodology is the same quantity: `0.10` is 10 percent.

A later configuration can score the same Gold actuals. `reproduce-assessment --config <path>` writes alternative results under `gold/scoring-alternative/<configuration_id>/`. It does not replace official `kinfield-score-1` rows.

Configuration validation rejects missing KPIs, duplicate identifiers, invalid subject assignments, negative weights, zero total weights, invalid curve points, scores outside 0–100, contradictory grade boundaries, unsupported directions, and invalid critical-condition definitions.
