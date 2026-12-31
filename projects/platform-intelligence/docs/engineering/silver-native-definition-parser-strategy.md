# Silver native definition parser strategy

## Local evaluation

| Option | Local result |
| --- | --- |
| Official Microsoft .NET TMDL deserialization | `dotnet` was not installed |
| `pythonnet` / TMDL Python packages | Not installed |
| Tabular Editor / pbi-tools | Not found |
| Existing repository inspection helpers | Decode and fingerprint only; not a Silver parser |
| Focused Python structural parser | Selected |

DE-06A already approved a documented subset TMDL parser with unsupported-construct recording. Official .NET deserialization remains an optional later adapter. This is not a conflicting architectural change.

## Selected implementation

- PBIR: JSON part parser
- PBIR-Legacy: distinct JSON adapter
- TMSL: JSON `model.bim` parser
- TMDL: focused Python subset parser
- Scanner: JSON extraction of acquired dataset structures

Parser version: `silver-parser-de06c-1`.

## Supported constructs

PBIR pages, visuals, filters, sorts, and direct field projections. PBIR-Legacy sections and visual containers. TMSL tables, columns, measures, partitions, relationships, roles, and expressions. TMDL tables, columns, measures, partitions, relationships, hierarchies, calculation groups, calculation items, roles, and shared expressions. Scanner tables, columns, measures, relationships, roles, and expressions.

## Unsupported or limited constructs

Unknown native parts, malformed parts, unsafe paths, unsupported payload types, and unrecognized TMDL children are recorded. Cultures have no approved physical table. Hierarchy levels are parsed for coverage and stored only as hierarchy identity in the approved schema. DAX and Power Query are not executed.

## Safety

Parsers consume decoded Bronze payloads in memory. They reject path traversal, oversized parts, invalid encodings, and malformed JSON. Parser failure does not remove artifact inventory.

## Portability

The selected parsers run on the local Python environment without a mandatory .NET dependency.
