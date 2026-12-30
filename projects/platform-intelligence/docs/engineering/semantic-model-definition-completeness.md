# Semantic model definition completeness

## Discovery

Candidates come from Scanner dataset inventory. Report discovery is not required. A failed Scanner run is not proof that no models exist.

## Eligibility and scope

A model is eligible when the capability is enabled and the model is inside discovered inventory and any configured allowlists. Empty allowlists do not expand scope beyond discovered inventory.

## Outcomes

Complete, unauthorized, unsupported, failed, pending, disabled, out of scope, and not due remain distinct. An inaccessible definition is not an empty model. Missing relationships or roles are not proof of absence.

## Coverage denominators

Coverage records discovered, eligible, out of scope, not due, attempted, complete, unauthorized, unsupported, failed, pending, unchanged, and changed counts. The same model is counted once even when several reports reference it.

Successful retrieval among attempted models is not tenant-wide coverage.

## Partial acquisition

A run can complete some models and leave others unauthorized or unsupported. Acquisition success is distinct from decoded inspection success.

## Checkpoints and recovery

Each model has an independent checkpoint. Report definition checkpoints remain independent. An interrupted operation resumes the original operation and does not submit a second POST. Changed configuration is not applied silently to an in-flight operation.

## Interpretation limitations

Decoded inspection can fail while original evidence remains preserved. Inspection is not a production parser.
