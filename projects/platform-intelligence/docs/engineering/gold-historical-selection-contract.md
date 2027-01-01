# Gold historical selection contract

Selection evaluates business validity and evidence eligibility separately.

- Event occurrence time determines whether activity falls inside the measurement period.
- Source observation time determines as-of dimension selection.
- Effective start and end determine ownership, permission, exception, and binding applicability.
- Evidence availability determines cutoff eligibility.
- Snapshot time is used when observation time is absent.
- Transformation execution time is not a business observation time.

A later-arriving observation does not supersede a newer source state merely because it arrived later. Relationships are not backdated without authoritative evidence. Incomplete inventory absence is not treated as deletion.

Original August cutoff is `2026-09-01T00:00:00Z`. Restated August cutoff is `2026-09-16T00:00:00Z`. Recovered 15 August activity is eligible only for the restated assessment.

Access selection uses the latest eligible workspace observation on or before the assessment date. For August, workspace `7ba399b7-ccbf-5108-93eb-a564095418b9` has a 24 August extract and no 31 August extract. Gold v2 uses the 24 August observation. Legacy Gold required the exact 31 August snapshot.
