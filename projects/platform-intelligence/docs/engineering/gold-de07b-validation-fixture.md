# Gold DE-07B validation fixture

Fixture baseline: `kinfield-gold-inventory-governance-validation-1`.

This baseline is isolated from `kinfield-evidence-4`. It is fictional, deterministic, and publication-eligible as a validation sample. It is not an authoritative historical baseline.

## Pipeline

1. Deterministic fictional source evidence generation: `validation/generate_gold_inventory_governance_validation_1.py`
2. Bronze persistence
3. Bronze integrity verification
4. `BronzeEvidenceReader`
5. Silver v2 transformation
6. Gold v2 transformation with `config/gold-validation-analytics.json`
7. Independently authored validation: `validation/validate_gold_inventory_governance_fixture.py`

Expected analytical outputs are not inserted into production Gold. Historical selection and evidence sufficiency logic are not bypassed.

## Coverage

The fixture exercises the 13 previously partially validated DE-07B scenarios, the empty and unknown personal-workspace populations, configurable access-threshold boundaries around `max_direct_users=8`, last-known versus assessment-confirmed access, attribute omission and clearing, and inactivity independence from official unused-content eligibility.

The original exactly-five-users wording is retained as a non-violating population. Additional populations test 7, 8, and 9 applicable direct non-administrator users, an approved exception, duplicate assignments, and administrator or group exclusions.

## Limitations

Where a source cannot naturally express a required condition, the fixture uses the existing simulator and supplementary contracts. It does not fabricate live API capabilities. Silver still coalesces an empty workspace `displayName` through `workspace.get("displayName") or workspace.get("name")`, so a cleared name is validated through provenance and remaining empty description evidence.

Independent expected results are authored from fixture constants. Gold v2 transformation modules are not imported by the fixture validator.

## Executed pipeline

- Bronze files persisted: 193
- Silver observations selected: 149
- Silver payloads read: 42
- Silver run: `sv2-421ddf409c5aa867`
- Gold run: `gv2-dba7a15b8e32c6b9`
- Independent fixture assertions: 49 passed, 0 failed
- Published samples: `sample-data/gold-validation/`

The fixture is publication-eligible as a validation sample. It is not an authoritative historical baseline.
