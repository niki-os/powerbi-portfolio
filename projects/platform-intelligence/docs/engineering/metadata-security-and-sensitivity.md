# Metadata security and sensitivity

Research date: 29 December 2026.

Preserving source evidence does not make every raw payload publicly accessible. Public demonstrations continue to use independently generated fictional data. `PROVENANCE.md` remains the provenance record. No employer metadata is used.

Related documents: [authority and provenance](metadata-authority-and-provenance.md), [architecture implications](metadata-architecture-implications.md).

## Sensitive acquisition risks

| Metadata | Risk |
| --- | --- |
| DAX expressions | Business logic disclosure |
| Power Query expressions | Server, database, path, and possible secret disclosure |
| Connection details | Infrastructure disclosure |
| Query parameters | Environment and credential-adjacent values |
| Embedded URLs | Internal endpoint disclosure |
| Report definitions | Layout, field bindings, custom visual configuration |
| Model security expressions | RLS and OLS logic |
| User and group assignments | Access and identity data |
| Notebook and pipeline definitions | Code, connections, and possible secrets |
| Annotations | Uncontrolled free text |

Credentials, tokens, secrets, and passwords are not acquisition targets. They can still appear inside expressions or connection definitions and must be treated as secret-risk evidence.

## Evidence protection boundaries

| Layer | Contents | Access |
| --- | --- | --- |
| Restricted raw evidence | Original API responses and definition parts | Operators and controlled engineering use |
| Operational metadata | Inventory, identifiers, completeness, non-secret configuration | Framework operations |
| Sanitized analytical metadata | Derived Silver and Gold fields with redaction where required | Analytical consumers |
| Public demonstration artifacts | Fictional, independently generated data only | Public portfolio |

## Recommended controls

- Keep original Bronze payloads unmodified.
- Store sanitized representations separately, with provenance pointing to the original hash.
- Do not log raw expressions, connection details, or definition payloads.
- Detect secret-like patterns in later processing without rewriting the original evidence.
- Restrict retention of raw definitions and expressions to the operational need.
- Continue to treat unauthorized resources as restricted, not empty.
- Do not publish raw tenant metadata.

A redaction process that silently changes original evidence while presenting it as an unmodified response is not acceptable.
