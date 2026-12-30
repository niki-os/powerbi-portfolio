# Metadata architecture implications for Bronze and Silver

Research date: 29 December 2026.

This document identifies requirements for DE-05 and DE-06. It does not design the final Silver schema, create Silver tables, or redesign Bronze.

Related documents: [security](metadata-security-and-sensitivity.md), [authority](metadata-authority-and-provenance.md), [roadmap](engineering-roadmap.md).

## Bronze requirements

Bronze must eventually accommodate:

- Original JSON responses, including nested scanner schema
- Multi-part item definitions
- Encoded definition payloads and decoded preservation strategy that does not destroy the original response
- Text-based definition files
- Potential binary definition parts such as images
- XMLA-derived observations if the optional adapter is approved
- Request and response metadata, including scanner flags
- Source-specific provenance
- Acquisition timestamps and effective timestamps
- Definition format versions
- Source-specific completeness, including `schemaRetrievalError`
- Content hashes
- Definition change history
- Parent-child acquisition relationships, such as scan to workspace to report
- Restricted evidence access
- Original versus sanitized representations

Current Bronze already stores payloads as received. That policy should remain. DE-05 should add request metadata and multi-part handling without rewriting historical evidence.

## Silver requirements

Silver must eventually accommodate:

- Stable artifact identities
- Subartifact identities for pages, visuals, tables, columns, and measures
- Historical metadata
- Entity renames
- Object deletions
- Multiple source observations
- Attribute-level authority
- Cross-workspace relationships
- Hierarchical metadata
- Many-to-many dependencies
- Direct versus derived relationships
- Evidence confidence
- Partial metadata coverage
- Security and sensitivity classifications
- Reusable activity and metadata intelligence

Premature Silver design that assumes scanner inventory grain would constrain later report and model intelligence. DE-06 should wait for approved acquisition scope and Bronze preservation of nested and definition evidence.

## Constraints carried forward

- Do not silently substitute one source for another.
- Do not treat missing schema as an empty model.
- Do not treat unauthorized definition retrieval as an empty report or model.
- Do not promote parsed dependencies to Microsoft-provided lineage.
- Do not change scoring or KPI definitions as a consequence of broader metadata acquisition.
