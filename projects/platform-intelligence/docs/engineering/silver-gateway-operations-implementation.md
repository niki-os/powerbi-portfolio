# Silver gateway operations implementation

Unsupported unattended Get Gateways acquisition remains explicit. The metadata baseline has no `powerbi.gateways` or `supplementary.gateway_inventory` observation, so `gateway_observation` is empty there. Gateway identity can still be established from supplementary availability evidence without labeling that evidence as a Get Gateways response.

The operational validation baseline includes supplementary gateway inventory. Availability intervals preserve available, unavailable, planned maintenance, and unknown states. Unknown intervals are not converted to available. Conflicting overlapping observations remain quality findings.

Scanner `gatewayId` references are recorded as gateway-dependency completeness. Missing gateway identifiers are not treated as proof that a model has no gateway.
