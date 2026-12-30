# Bronze demonstration guide

Run these commands from `projects/platform-intelligence`.

## Generate fictional evidence

```text
python validation/generate_de05_samples.py . runtime/de05-samples sample-data/bronze
```

This generates tenant state, runs acquisition, persists Bronze evidence, and exports repository samples.

## Inspect Bronze

```text
python -m platform_intelligence --project . --runtime runtime/de05-samples inspect-bronze
python -m platform_intelligence --project . --runtime runtime/de05-samples list-bronze-observations --source fabric.semantic_model_definition
python -m platform_intelligence --project . --runtime runtime/de05-samples inspect-bronze-storage
python -m platform_intelligence --project . --runtime runtime/de05-samples verify-bronze-integrity
```

## Historical selection and replay

```text
python -m platform_intelligence --project . --runtime runtime/de05-samples select-bronze-evidence --cutoff 2026-12-15T12:00:00Z
python -m platform_intelligence --project . --runtime runtime/de05-samples replay-bronze-evidence --cutoff 2026-12-15T12:00:00Z
```

## Restricted payload inspection

```text
python -m platform_intelligence --project . --runtime runtime/de05-samples inspect-bronze-payload --observation OBSERVATION_ID --restricted
```

## Sample export and verification

```text
python -m platform_intelligence --project . --runtime runtime/de05-samples export-bronze-samples --destination sample-data/bronze --baseline kinfield-metadata-acquisition-1
python -m platform_intelligence --project . --runtime runtime/de05-samples verify-bronze-samples --destination sample-data/bronze
```

## Browse committed samples

Open [sample-data/bronze/README.md](../../sample-data/bronze/README.md). The committed samples can be inspected without running Python.
