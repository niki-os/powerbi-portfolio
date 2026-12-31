# Silver expression dependency strategy

Status: DE-06D focused subset. Expressions are not executed.

## Parser evaluation

Local options considered:

- Existing repository tooling: no comprehensive DAX or M parser was present
- Tokenization and limited grammar: selected
- Engine-derived XMLA adapters: deferred; live connectivity is out of scope

## Supported DAX subset

Parser version: `silver-dax-refs-1`

Supported:

- Qualified `Table[Object]` references
- Quoted table names
- Unqualified `[Measure]` references
- Comments and string literals ignored
- `VAR` names treated as local when referenced without brackets
- `SELECTEDMEASURE` and related functions marked dynamic and partial

Unsupported or incomplete:

- Dynamic measure selection
- Full DAX grammar
- Visual calculations
- Format-string expressions (`dax_format`) recorded as unsupported
- Role filter expressions recorded as unsupported

Unqualified references resolve only to a unique measure name in the same semantic model. A bracketed token is not assumed to be a measure when resolution fails. A qualified reference is not assumed to be a column when a measure of the same name exists; that case is ambiguous.

## Supported Power Query subset

Parser version: `silver-m-refs-1`

Supported: explicit references to known shared expression names, including `#"Name"` quoting.

Unsupported: arbitrary M identifiers, SQL column lineage, data-source execution.

When no shared-expression inventory is available, M analysis is recorded as unsupported. Original restricted expressions remain in `model_expression`.

## Provenance

Each dependency stores owner object key, extracted reference, parser status, source observation, and lineage identifier. Full expression text is not copied into ordinary relationship tables.

## Versioning

Parser version changes require a full rebuild. Incremental state is incompatible across parser versions.

## Validation scope

Independent expected sets were specified for Revenue, Gross Profit, comments, strings, quoted identifiers, and variables. Fixture accuracy is not a claim of comprehensive DAX or M parser accuracy.
