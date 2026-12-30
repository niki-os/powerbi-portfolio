# DE-05 validation results

No live Microsoft tenant was contacted.

## DE-05 scenarios

`python -m platform_intelligence --project . --runtime runtime/de05-suite5 run-de05-scenarios --output runtime/de05-suite5`

Scenarios A through AI passed in 292.390 seconds.

Sanitized results: `docs/engineering/de05-evidence/scenario-results.json`.

AF historical analytical regression is executed separately and recorded below. The suite records that separation.

## Independent validation

`python validation/validate_de05_bronze.py . runtime/de05-samples sample-data/bronze runtime/de05-independent.json`

Passed. Independent SHA-256 checks covered 122 runtime observations and 44 original sample files. Expected hashes were calculated with `hashlib.sha256`, not with the Bronze store helper.

## Integrity, recovery, and security

- Sample runtime integrity: 122 observations, no missing or corrupt payloads.
- Historical replay runtime integrity: 5,133 observations, no missing or corrupt payloads.
- Scenarios Q, R, S, T, U, V, and W passed for corruption, missing payload, interrupted writes, checkpoint safety, concurrent duplicates, and recovery idempotency.
- Scenarios X, Y, Z, AA, AB, and AC passed for restricted separation, sentinel protection, unsafe paths, fictional export, publication rejection, and sample integrity.

## Historical analytical compatibility

Executed with isolated runtime `%TEMP%\de05-baseline-runtime` and analytics `%TEMP%\de05-baseline-analytics`. Replay completed before analytics validation. Versioned Bronze integrity was verified before analytics began.

| Step | Result |
| --- | --- |
| Generate | `activity=19932 refreshes=2881 snapshots=44` |
| Validate evidence | Passed |
| Replay | `manifests=4423 incomplete=0 snapshots=44` |
| Recover activity | Day `2026-08-15` complete |
| Build analytics | `silver_activity=19997 kpi_rows=176` |
| Run assessments | `kpi_scores=176 subjects=48 platforms=8 critical=32 opportunities=171` |
| Independent analytics validation | Passed, 176 combinations |
| Inventory Hygiene validation | Passed, 8 assessments |
| Scoring validation | Passed, 484 checks |
| December official platform score | `71.64272297979521` |
| Expected analytics hash | `8F5E0ABED6E04A20F319BE7F561B0E9ED5D3507983D56AFB117DE94A0A084F59` |
| Expected scoring hash | `33D7B5526239ABB75F2BC3F1DA48130ABEA7A6B48D8F5A933BDEA2D3ACD4BF22` |

The versioned store recorded 5,133 observations for this historical runtime. That count is not required to equal the 4,423 legacy manifests.

## Integrated metadata baseline

Sample acquisition used `kinfield-tenant-state-5` and `source-catalog-2`. Report definition coverage remained 13 discovered and 11 complete. Semantic model definition coverage remained 9 discovered and 7 complete resources. `kinfield-evidence-4` was not combined with this metadata baseline.

## Regression

| Command | Collected result |
| --- | --- |
| `python -m platform_intelligence validate-catalog` | source-catalog-1 valid, 49 sources. source-catalog-2 valid, 51 sources |
| `pytest tests/unit tests/integration` | First completed run after the observation-identity fix: 2 failed, 120 passed in 334.87s. Isolated ingestion rerun after resource persistence: 25 passed. Final run: 122 passed in 341.62s |
| `python -m platform_intelligence run-de04-scenarios --output runtime/de04-final` | Scenarios A-S passed |
| `python -m platform_intelligence run-de041b-scenarios --output runtime/de041b-final` | Scenarios A-T passed |
| `python -m platform_intelligence run-de041c-scenarios --output runtime/de041c-final` | Scenarios A-X passed |
| `python -m platform_intelligence run-de041d-scenarios --output runtime/de041d-rerun` | Scenarios A-AE passed |
| `python -m platform_intelligence run-de041e-scenarios --output runtime/de041e-final` | Scenarios A-AE passed |
| `pytest tests/analytics tests/scoring tests/test_powerbi_export.py` | 50 passed in 213.85s with `KINFIELD_BRONZE=%TEMP%\de05-baseline-runtime` |

Overlapping suite totals are not combined.

## Actual failures

- An earlier DE-05 suite failed scenario AI because DE-04.1C scenario K raised `StopIteration`. Incremental definition reacquisition collided on observation identity. Observation identity now includes acquisition time and acquisition execution identifier. The isolated C suite and later DE-05 suites passed.
- A later DE-05 suite failed scenarios V and AE. Concurrent writes raised a Windows path-containment error, and the first legacy-import check found no manifests. Path containment no longer depends on `Path.resolve()`, and AE now imports a copied legacy manifest tree. The isolated rerun passed.
- Unit tests failed `test_core_discovery_and_fanout_use_api_identifiers` and `test_restricted_refresh_history_is_unauthorized_not_empty` because fan-out persistence omitted resource identifiers. Resource identifiers are now stored on those observations. The isolated ingestion rerun passed, and the final unit suite passed 122.
- A later DE-05 suite failed AI because DE-04.1D scenario Z made no definition posts on a long nested output path after folder names were lengthened. Folder names were restored. The isolated D suite and the final DE-05 suite passed.
- The previously intermittent `test_scanner_resume_polls_existing_job` did not fail in the final unit runs. It remains an open DE-09 isolation gap.

## Interrupted runs

None of the passing final regression commands were interrupted.

## Reruns

DE-05 scenarios, unit tests, definition suites, and sample export were rerun after the recorded fixes. A passing rerun is not treated as proof that an earlier failure was environmental.

## Unexecuted validation

- Live tenant validation
- Cloud storage adapters
- Enterprise encryption, RBAC, retention, and audit
- Production definition parsers
- Formal enterprise-scale storage testing
