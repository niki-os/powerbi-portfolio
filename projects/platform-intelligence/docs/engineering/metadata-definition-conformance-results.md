# Metadata definition conformance results

Research date: 30 December 2026. Validation command: `python validation/validate_definition_conformance.py runtime/conformance.json`.

`jsonschema` is not installed and was not added. Official schemas were downloaded and checked for required properties. This is not a full schema compile.

## PBIR validation

Official schemas downloaded:

- `definitionProperties/2.0.0`
- `definition/report/3.1.0`
- `definition/pagesMetadata/1.0.0`
- `definition/page/2.0.0`
- `definition/visualContainer/2.0.0`

Required properties were present on `definition.pbir`, `pages.json`, `page.json`, and `visual.json`. Documented required parts were present. Page order, hidden page, tooltip page, drillthrough page, visual positions, visual types, and `Sales.Revenue` binding were inspected.

Validation strength: JSON syntax, required-property checks against downloaded schemas, and selected property inspection.

## PBIR-Legacy validation

`report.json` and `definition.pbir` were present and JSON-decoded. Selected section and visual container properties were inspected. No official PBIR-Legacy JSON schema was compiled.

## TMDL validation

Documented TMDL parts were present, including `definition/database.tmdl`, `definition/model.tmdl`, tables, relationships, expressions, roles, and cultures. Declarations for tables, columns, calculated columns, measures, relationships, partitions, shared expressions, calculation groups, calculation items, hierarchies, roles, RLS, OLS `metadataPermission`, and cultures were inspected.

No official local TMDL deserializer was available. XMLA dependencies were not installed. TMDL was not loaded into a model.

## TMSL validation

`model.bim` decoded as JSON and contained `compatibilityLevel`, tables, columns, measures, relationships, partitions, and roles. Relationship endpoints `Sales.OrderDate`, `Sales.ShipDate`, and `Calendar.Date` exist. Valid JSON is not treated as complete TMSL conformance.

## Relationship corrections

The previous inactive relationship reused `Sales.OrderDate` to `Calendar.Date`. The corrected pattern is:

- Active: `Sales.OrderDate` to `Calendar.Date`
- Inactive: `Sales.ShipDate` to `Calendar.Date`

`ShipDate` exists in Scanner metadata, TMDL, and TMSL. Report fixtures do not bind `ShipDate`.

## Structural integrity checks

Referenced tables and columns exist in the complete fictional fixtures. Hierarchy levels reference existing columns. Report measure and column bindings used in the evidence chain resolve to model objects by validation matching. Intentional malformed, unsafe, unauthorized, and unsupported fixtures remain negative tests.

## Validation tooling

- Local JSON decode
- Downloaded official JSON schemas and required-property checks
- TMDL declaration inspection
- Cross-reference checks

## Schema versions

The schema URLs above identify the versions used. Schema `$id` values matched those URLs.

## Remaining conformance limitations

- Full JSON Schema compilation was not executed.
- TMDL deserialization was not executed.
- TMSL structural review is selected property inspection.
- No semantic model was executed.
- Live service definitions were not retrieved.
