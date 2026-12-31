# Gold cutover and rollback plan

No cutover is authorized during DE-07A. Legacy Silver and Gold remain authoritative until DE-07F owner acceptance.

## Parallel execution

- Legacy runtime: existing analytics Gold from legacy Silver
- New runtime: separate Silver v2 and proposed Gold locations
- Versioned analytical contracts
- Parallel result comparison for all eight assessment identities
- Expected semantic differences documented before comparison
- Unexpected discrepancies investigated before acceptance

## Expected semantic differences

Silver v2 preserves observation history, missing telemetry, complete-empty licenses, and unresolved bindings. Gold must not treat those states as negative business facts. Row-count equality with legacy snapshot tables is not an acceptance criterion.

## Acceptance criteria

- Targeted Silver corrections completed and independently validated
- All 22 KPI definitions reproduced or explicitly deferred by owner decision
- Historical assessments reconstructed without current-state leakage
- Original and restated August coexist
- Scoring interface compatible with unchanged scoring definitions
- Power BI compatibility export available or breaking changes accepted
- Independent validation passed
- Owner acceptance recorded

## Cutover controls

- No cutover without DE-07F approval
- No baseline promotion
- No legacy retirement before acceptance
- Consumer compatibility export retained through rollback window

## Rollback

Restore the legacy Silver Gold path. Keep legacy Silver until rollback is no longer required. Do not delete `kinfield-evidence-4` analytical outputs.

## Legacy retirement prerequisites

Owner acceptance of DE-07F, successful rollback drill, consumer confirmation, and a later explicit retirement decision.
