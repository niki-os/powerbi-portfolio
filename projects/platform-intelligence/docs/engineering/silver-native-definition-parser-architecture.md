# Silver native definition parser architecture

Status: DE-06C implemented the approved parser architecture with a documented Python subset. Official .NET TMDL deserialization remains optional and was unavailable locally.

## Supported formats

- Scanner metadata JSON
- PBIR
- PBIR-Legacy
- TMDL
- TMSL

## Recommended strategy

| Format | Strategy |
| --- | --- |
| Scanner JSON | Python JSON extraction against the documented scanner contract |
| PBIR | JSON part parsing of definition parts retrieved through the Bronze reader |
| PBIR-Legacy | JSON parsing of `report.json` and `definition.pbir` |
| TMSL | JSON parsing of `model.bim` |
| TMDL | Optional adapter. Prefer documented TMDL contracts. Do not assume a production-quality Python TMDL parser is easy |

Official TMDL deserialization should be an optional parser adapter or a later .NET helper, not a required DE-06B dependency. DE-06C can start with a documented subset parser that records unsupported constructs.

## Parser output contract

Each parser produces parsed entities, attributes, source object identifiers, parent identifiers, source part references, parse status, format version, parser version, unsupported constructs, unknown properties, warnings, errors, and evidence lineage.

Statuses:

- Successful complete parsing
- Successful partial parsing
- Unsupported format version
- Unsupported construct
- Malformed content
- Missing required parts
- Missing optional parts
- Unresolved references

Unknown properties remain in Bronze. Unparsed content is not treated as nonexistent.

## Security

Parsers must never execute DAX, Power Query, SQL, or scripts. They must not connect to referenced data sources or fetch external resources. Payload size, recursion, and malformed input limits are required.

## POC evidence

POC 2 decoded actual definition parts through the Bronze reader:

- Sales Performance PBIR: 17 parts
- A PBIR-Legacy report: 2 parts (`definition.pbir`, `report.json`)
- Shared model TMDL: 13 parts
- Shared model TMSL observations: 2 parts (`definition.pbism`, `model.bim`)

The POC used Base64 part extraction only. It is not a production parser. Unknown simulator keys such as `simulatorNote` were observed and must remain preserved.

## Dependency parsing

POC 8 confirmed that `SUM(Sales[Amount])` and `Sql.Database` are present in fictional expressions. Substring presence is not a dependency parser. Dynamic references, complex filter contexts, and escaped identifiers remain unsupported until a real parser is implemented and independently validated.

XMLA remains optional future enrichment and is not implemented in DE-06.
