# Gold consumption attribution reconciliation

Canonical activity events: 19997.

Silver attribution rows: 39967. Kinds: `{"direct_report": 19992, "event_level_model": 19947, "indirect_model": 4, "missing_historical_binding": 1, "direct_model": 1, "competing_structural_binding": 22}`.

December Gold attribution rows: 39967. Consumption-eligible rows: 39904.

Direct report consumption-eligible rows: 19952. Direct report non-consumption rows: 40.

Event-level model rows: 19947. Indirect model rows: 4. Direct model rows: 1. Competing structural rows excluded from consumption: 22.

August original attributed events: 10531. August restated attributed events: 10599. The 68-event recovery distinction is preserved.

The remaining unresolved outcome is `ExportReport` event `17e41285dd5f323f2e47f4ad2e14c9af7d6480344a37295bc7a33839ded6533c` on 2026-12-12. Report `d68b6ba4-7c74-57c3-b03c-8aa39ec6f129` has resolved direct report consumption and is new content. Model attribution remains unresolved because no historically valid binding exists. Candidate model `2cfecd7b-7a4c-559a-8133-b4d62a4d9d51` is new content on 15 December, so the uncertainty does not change the unused-content KPI.

Model `a118e99c-cf4d-5817-a886-8209275d2426` has one verified event-level `ViewReport` consumption on 2026-12-02. It remains unused through November and used on 15 December. Unused numerator identities match legacy Gold.

Qualifying consumption events reported in DE-07A.1 remain 19,953. Direct report attribution rows are 19,992 and include non-consumption operations. Not every direct report attribution row is qualifying consumption.
