# Gold content inactivity contract

Inactivity evaluation preserves:

- Last qualifying consumption timestamp
- Activity coverage start and end
- Coverage gaps
- Unresolved attribution exposure
- Exact inactivity age
- Inactivity lower bound
- Inactivity evidence classification
- Usage classification
- Assessment context

Approved exact buckets: 30 days or less, 31-60, 61-90, 91-180, 181-365, and more than 365 days.

Bounded and unknown inactivity remain outside exact buckets. A lower bound is not represented as an exact duration. Incomplete activity coverage does not produce unused status.

Where no consumption is observed, creation time is used as an inactivity reference only when complete eligible lifetime coverage supports the inference.
