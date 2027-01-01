# Gold evidence sufficiency implementation

`fact_evidence_sufficiency` stores one row for each of the 56 candidate KPI-assessment dispositions.

Preserved independently:

- Numerator evidence
- Denominator evidence
- Population eligibility
- Source completeness
- Temporal coverage
- Unresolved attribution
- Missing classifications
- Applicable exceptions
- Business rule version
- Reason codes

Missing evidence is not converted to zero. Complete-empty permission responses remain distinct from missing extracts. Unauthorized or truncated responses are not treated as complete-empty.

Scoring weights, grades, curves, and critical-condition caps are not embedded. The sufficiency table is the stable interface for later scoring integration.
