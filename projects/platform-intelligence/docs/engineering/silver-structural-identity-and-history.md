# Silver structural identity and history

## Identity

Artifact identity remains `hash(tenant_id|resource_type|native_id)`.

Subartifact identity is parent-scoped:

- `page_key = hash(report_page|report_key|page_name)`
- `visual_key = hash(report_visual|page_key|visual_name)`
- `table_key = hash(model_table|model_key|table_name)`
- `column_key = hash(model_column|table_key|column_name)`
- `measure_key = hash(model_measure|table_key|measure_name)`

`Sales[Revenue]` and `Finance[Revenue]` remain distinct. Display names are not identity.

## Rename limitations

The acquired fictional TMDL definitions do not include lineage tags. Name-based fallback identity does not claim continuity across renames. A measure rename in the isolated structural fixtures creates a new measure identity and preserves the earlier identity as historical evidence.

Page identity uses the native page name. A display-name change does not create a new page identity.

## History

Each definition observation produces independent structural observations. Repeated unchanged definitions append history. Incomplete definitions do not delete previously observed objects. Unauthorized definitions are not represented as empty definitions.

Late-arriving evidence is stored with its evidence availability time. Cutoff reconstruction uses availability, not arrival order alone.

Current-state structural views select child objects from the latest complete parent definition of each native format. Selection uses Bronze `source_observation_time` when the reader provides it, then evidence availability. Approved observation schemas do not add a `source_observation_time` column; the transformation writes a local timing sidecar for exploration. Incomplete, unauthorized, failed, and unsupported definitions do not become current structure. A later-available older source observation does not supersede a newer source observation. When TMDL and TMSL both exist for one model, both format-specific current structures remain visible.

## Source authority

Report page structure prefers native report definitions. Model schema objects prefer native model definitions and fall back to Scanner. Competing observations remain stored.
