# Definition acquisition shared architecture

DE-04.1D reuses one definition acquisition path for report definitions and semantic model definitions.

## Shared components

- `definition_capabilities.py` loads, validates, and fingerprints optional definition capability configuration
- `definition_evidence.py` preserves checksums, inspects parts, fingerprints content, and rejects unsafe paths
- `IngestionEngine` definition planning, due-state, long-running operation polling, recovery, classification, and completeness
- Trusted Fabric operation destinations
- Conservative rate limiting and retry of GET status and result calls
- Independent checkpoints per source and resource

## Resource-specific components

| Concern | Report definitions | Semantic model definitions |
| --- | --- | --- |
| Capability file | `config/report-definition-capabilities.json` | `config/semantic-model-definition-capabilities.json` |
| Source | `fabric.report_definition` | `fabric.semantic_model_definition` |
| Discovery | Scanner report inventory | Scanner dataset inventory |
| Endpoint | `/reports/{reportId}/getDefinition` | `/semanticModels/{semanticModelId}/getDefinition` |
| Formats | PBIR, PBIR-Legacy | TMDL, TMSL |
| Unsupported skip | Paginated reports | RealTime models identified by Scanner convention |
| Allowlist | `report_allowlist` | `semantic_model_allowlist` |

Compatibility wrappers remain in `report_definition_capabilities.py` and `report_definition_evidence.py`.

## Configuration

Both capabilities are disabled by default, independently enabled, and independent of Preview sources. Empty allowlists mean discovered inventory only.

## Discovery and modes

Candidates are deduplicated by workspace and resource identifier. The four modes are initial, incremental, reconciliation, and targeted. Incremental selection uses modified-workspace membership as a conservative signal. Reconciliation revisits eligible resources. Targeted acquisition does not advance unrelated checkpoints.

## Long-running operations

Immediate `200` and asynchronous `202` responses are supported. Operation keys for reports remain the report identifier. Semantic model operations use `semantic_model:{id}` so the two capabilities cannot collide. Resume restores the original operation kind and configuration.

Ambiguous POST submissions are not retried. GET status and result calls may retry `429` and `5xx`. Untrusted operation hosts are rejected without forwarding the authorization token.

## Evidence and fingerprinting

Original response bytes, checksums, and content fingerprints are stored separately. The fingerprint includes returned format, part paths, payload types, and decoded part bytes. Envelope order, Base64 representation, operation identifiers, timestamps, and headers are excluded. Formatting-only changes change the fingerprint. A matching fingerprint is not semantic equivalence.

## Security

Decoded inspection is labeled and stored separately from original evidence. Ordinary logs do not include definition bodies, payloads, or expressions. Unsafe part paths cannot write outside the inspection location.

## Remaining duplication

Report and semantic model fixtures remain separate. Format-specific validation remains separate. Catalog entries remain separate sources. Operation status and result endpoints are supporting contracts, not additional business sources.

## DE-04.1C compatibility

Report definition commands, configuration, evidence layout, and scenario behavior remain available. DE-04.1C scenarios were rerun after the shared refactor.
