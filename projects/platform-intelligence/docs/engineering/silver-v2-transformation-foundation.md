# Silver v2 transformation foundation

Silver v2 processing is organized as evidence selection, source extraction, entity construction, identity, history, reconciliation, quality, provenance, persistence, exploration, and publication.

## Contracts

`silver_v2.contracts` loads the approved machine-readable contracts and generates Arrow schemas from them. Output validation checks required fields, primary keys, and implemented foreign keys.

## Evidence

`BronzeEvidenceReader.verify`, `enumerate`, and `get_payload` are the only Bronze inputs. Integrity failure stops the transformation. Evidence available after the configured cutoff is excluded.

## Identity

Keys are SHA-256 of `tenant_id|resource_type|native_id`. Display names are not identities. Observation identifiers are distinct from entity keys.

## History and reconciliation

Observations append. Current workspace selection prefers `fabric.admin_workspaces` and falls back to Scanner attributes when the preferred observation omits a value. Competing observations remain stored.

## Persistence

Parquet is written to a staging directory, validated, then promoted. Transformation state is separate from acquisition checkpoints. A failed run does not advance successful state.
