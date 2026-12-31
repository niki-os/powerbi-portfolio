# Silver operational completeness and quality

Operational completeness is recorded at source, extraction window, resource, event, interval, principal, incident, and gateway-dependency grain.

The following states remain distinguishable: complete, complete empty, partial, truncated, unauthorized, failed, missing, unsupported, unavailable, recovered, and duplicate extraction.

Missing evidence is not converted to a negative observation. Quality findings remain traceable to source observations. Restricted expression and data-source values are not copied into quality records.

Historical reconstruction uses evidence availability cutoffs. Later observations do not silently rewrite earlier eligible evidence.
