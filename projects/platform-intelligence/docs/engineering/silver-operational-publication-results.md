# Silver operational publication results

Publication used actual validated Parquet from `kinfield-metadata-acquisition-1`. Rows were not manually constructed.

Operational metadata-baseline tables are small, so the published CSVs contain the full runtime population. Published counts are runtime counts.

| Table | Runtime rows | Published rows | Disposition |
| --- | --- | --- | --- |
| activity_event | 6 | 6 | published |
| activity_classification | 6 | 6 | published |
| activity_attribution | 9 | 9 | published |
| activity_coverage_period | 1 | 1 | published |
| activity_taxonomy | 31 | 31 | published |
| refresh_event | 6 | 6 | published |
| refreshable_observation | 9 | 9 | published |
| gateway | 1 | 1 | published |
| gateway_observation | 0 | 0 | schema only; inventory acquisition unavailable |
| gateway_availability_interval | 1 | 1 | published |
| capacity_utilization_observation | 1 | 1 | published |
| user_license_assignment | 3 | 3 | published |
| license_sku | 1 | 1 | published |
| employment_status_observation | 0 | 0 | schema only; source missing on metadata baseline |
| quarantine_record | 0 | 0 | schema only; no quarantined metadata-baseline records |

Confidential operational tables are published only because the evidence is fictional. Restricted structural tables remain unpublished.

Sampling was not required for the metadata baseline. The operational validation baseline is unpublished and used only for independent scenario validation.

Reproduction:

```text
python -m platform_intelligence --project . --runtime runtime/de05-samples transform-silver-v2 --bronze runtime/de05-samples --baseline kinfield-metadata-acquisition-1 --output runtime/silver-v2
python -m platform_intelligence --project . --runtime runtime/de05-samples publish-silver-samples --destination sample-data/silver
```
