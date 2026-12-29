# Activity operation classification

Classification version: `kinfield-activity-ops-1`.

The mapping lives in `config/activity-operations.json`. Gold diagnostics, unused-content calculation, and the independent validators all use that contract. Operation lists are not copied into DAX.

Public sources:

- Fabric and Power BI operation list: https://learn.microsoft.com/en-us/fabric/admin/operation-list (updated 12 November 2026)
- Activity log guidance: https://learn.microsoft.com/en-us/power-bi/guidance/admin-activity-log
- Activity events API: https://learn.microsoft.com/en-us/rest/api/power-bi/admin/get-activity-events

Unknown operations stay `unclassified`. They are not treated as consumption or maintenance.

## Consumption

These documented operations represent access to or analytical use of content.

| Operation | Display name | Attribution |
| --- | --- | --- |
| `ViewReport` | Viewed Power BI report | Report, plus historically bound semantic model when the binding is known |
| `ViewDashboard` | Viewed Power BI dashboard | Dashboard only. Current Silver activity does not retain dashboard identifiers |
| `DownloadReport` | Downloaded Power BI report | Report, plus historically bound semantic model when known |
| `ExportReport` | Exported Power BI report or report visual data | Report, plus historically bound semantic model when known |
| `ExportTile` | Exported Power BI tile data | Dashboard only |
| `PrintReport` | Printed Power BI report page | Report, plus historically bound semantic model when known |
| `PrintDashboard` | Printed Power BI Dashboard | Dashboard only |
| `AnalyzeInExcel` | Analyzed Power BI report | If `ReportId` is present, report and bound model. If only `DatasetId` is present, semantic model |
| `AnalyzeInExcelReport` | Analyze In Excel Report | Report, plus historically bound semantic model when known |
| `AnalyzeInExcelDataset` | Analyze In Excel Dataset | Semantic model only. Bound reports are not consumed by direct model analysis |

`ViewReport` is also generated per page when a report is exported. Those events remain consumption. Each source event is attributed once per item.

## Not consumption

| Category | Operations |
| --- | --- |
| Creation and authoring | `CreateReport`, `CreateDataset`, `EditReport`, `EditDataset`, `ImportArtifactStart`, `ImportArtifactEnd` |
| Maintenance and upkeep | `RefreshDataset`, `RefreshDatasetFromExternalApplication`, `UpdateDataset`, `EditDatasetProperties` |
| Administration and governance | `PublishToWebReport`, `ShareReport`, `UpdateWorkspaceAccess`, `GetReportsAsAdmin`, `GetUnusedArtifacts` |
| Other | `ViewMetadata`, `RunEmailSubscription` |

These operations do not reset inactivity age.

## Left unclassified

| Operation | Reason |
| --- | --- |
| `AnalyzedByExternalApplication` | The display name mentions semantic-model analysis, but the public note says only that users interact with the service |
| `ExportArtifact` | Item export to another file format is not documented as analytical consumption |
| `ExportArtifactDownload` | Completion of a pptx or pdf export job is not a second documented consumption of the source item |
| `GenerateEmbedToken` | Token generation can precede embedded viewing, but the operation itself is not the view |

## Attribution rules

- Direct report consumption uses `ReportId`.
- Direct semantic-model consumption uses `DatasetId` only for model-scoped operations.
- Report consumption attributes the historically valid report-to-model binding on or before the event date. Cross-workspace bindings are included when the historical snapshot records them.
- Direct model analysis does not consume reports bound to that model.
- Dashboard operations are classified as consumption but are not attributed to reports or models without retained dashboard identifiers.
- Duplicate `event_id` values are ignored after the first available copy.
- Events after the assessment date, or on days unavailable by the evidence cutoff, are excluded.
- Missing item identifiers leave the event unattributed.
- Deleted items can still receive historical attribution. Inventory membership remains the assessment snapshot.

`FactConsumptionAttribution` stores the source event, item, and attribution method.

## Limitations

The activity log is not a complete OneLake data-plane source. Paginated-report rendering, some XMLA queries, and embed views that never emit a classified consumption operation are outside this mapping. Usage & Adoption KPIs still use their approved `ViewReport` contracts. Those KPIs are listed for later review in `docs/content-inactivity.md`.
