# Gold model freshness implementation

Freshness remains at semantic-model grain.

Preserved:

- Last successful refresh timestamp
- Latest refresh attempt and status
- Refresh dependency
- Applicable freshness threshold
- Time since last successful refresh
- Time beyond threshold
- Freshness classification
- Evidence sufficiency
- Associated report population

A failed refresh does not reset the last successful refresh timestamp. Missing refresh history is not treated as success. Unknown freshness is not treated as confirmed stale.

Stale models with no associated report remain in the official model-grain KPI. Affected reports are diagnostics and are not additional stale models.

The approved contract uses per-model `required_freshness_hours`, not a universal 36-hour or eight-day threshold.
