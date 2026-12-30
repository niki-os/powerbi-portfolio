# Scanner metadata security

Detailed Scanner responses can contain DAX, Power Query, server and database names, connection details, user and group identifiers, and artifact access assignments.

## Implemented protections

- Original response bytes are stored only under the runtime Bronze directory.
- `projects/platform-intelligence/.gitignore` excludes `runtime/`.
- Ordinary execution logs redact authorization material and keys named expression, connection details, connection string, filter expression, body, or payload.
- Run summaries record capability flags, fingerprints, counts, and statuses. They do not include Scanner response bodies.
- Scan submission failures record an ambiguous-outcome summary and do not include the response body.
- Demonstration fixtures use fictional sentinel values such as `sentinel-sql.kinfield.example`.

## Original versus sanitized evidence

Original evidence is the unmodified response stored in Bronze. This phase does not produce a sanitized copy of Scanner payloads. If a later phase creates one, it must be stored separately, labeled sanitized, and linked to the original evidence.

## Limitations

Git ignore rules are not an enterprise security boundary. Local runtime files are not encrypted by this phase. Access control depends on the local filesystem. A complete evidence security architecture remains DE-05 work.

Do not commit unrestricted runtime payloads. Public demonstration artifacts must not contain real tenant metadata.
