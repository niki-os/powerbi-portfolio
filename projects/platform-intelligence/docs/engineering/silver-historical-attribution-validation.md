# Silver historical attribution validation

## Distinctions

1. Activity event occurrence time
2. Relationship effective time
3. Relationship observation time
4. Evidence availability time
5. Assessment evidence cutoff

A relationship observed after an event may support attribution only when authoritative effective time covers the event and the evidence is eligible at the assessment cutoff. A later observation alone does not prove earlier existence.

## Integration walkthroughs

| Case | Result |
| --- | --- |
| Binding observed before the event (`evt-before`) | `indirect_model` |
| Later-acquired evidence with earlier effective time (`evt-effective`) | `indirect_model` |
| Later-acquired evidence without earlier effective time (`evt-late`) | `missing_historical_binding` |
| Binding change between events | Different model targets before and after |
| Cross-workspace binding (`evt-cross`) | `indirect_model` |
| Original August cutoff | 0 August 15 events |
| Restated August cutoff | 68 August 15 events |

## Metadata baseline

The three metadata-baseline `ViewReport` events remain `missing_historical_binding`. Bindings arrived after the events and no authoritative earlier effective time exists.

## Historical population

- `direct_report`: 19,992
- `indirect_model`: 19,196
- `missing_historical_binding`: 420
- `conflicting_historical_binding`: 336
- `direct_model`: 5

Field-level, measure-level, visual-level, and page-level consumption were not inferred.
