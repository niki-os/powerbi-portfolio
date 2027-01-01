# Event-level model identifier source semantics

Retrieval date: 1 January 2027. Live Microsoft tenant endpoints were not contacted.

Taxonomy version remains `kinfield-activity-ops-1`. Qualifying consumption classifications were not changed.

## Documentation reviewed

| Source | URL | Relevant finding |
| --- | --- | --- |
| Admin - Get Activity Events | https://learn.microsoft.com/en-us/rest/api/power-bi/admin/get-activity-events | The official sample `ViewReport` response includes `ReportId`, `DatasetId`, and `DatasetName`. Other sample `ViewReport` rows omit those fields, so the identifier is optional. |
| Track user activities in Power BI | https://learn.microsoft.com/en-us/power-bi/guidance/admin-activity-log | The sample `ViewReport` activity record includes `DatasetId` and `DatasetName`. |
| Fabric operation list | https://learn.microsoft.com/en-us/fabric/admin/operation-list | `ViewReport` is recorded when a report is viewed. A `ViewReport` event is also generated per page when exporting a report. |
| Microsoft 365 Management Activity schema | https://learn.microsoft.com/en-us/office/office-365-management-api/office-365-management-activity-api-schema | The Power BI schema documents `DatasetName` as the name of the dataset where the event occurred. `DatasetId` is not independently defined in that schema table. |

## Operation-specific findings

| Operation | Qualifying consumption | Native model field | Semantics established | Attribution method |
| --- | --- | --- | --- | --- |
| `ViewReport` | Yes | `DatasetId` | Documented sample and activity-log guidance pair `DatasetId` with the viewed report. Schema documents the dataset where the event occurred. | Verified event-level model evidence |
| `DownloadReport` | Yes | `DatasetId` when present | Public documentation does not independently define `DatasetId` for this operation. | Historical binding fallback |
| `ExportReport` | Yes | `DatasetId` when present | Public documentation does not independently define `DatasetId` for this operation. Export can also emit `ViewReport` events. | Historical binding fallback |
| `PrintReport` | Yes | `DatasetId` when present | Public documentation does not independently define `DatasetId` for this operation. | Historical binding fallback |
| `AnalyzeInExcel` | Yes | Contextual | Operation may apply to a report or semantic model. Identifier semantics are not treated as verified event-level model consumption. | Historical binding fallback when a report is present |
| `AnalyzeInExcelReport` | Yes | Contextual | Same conservative treatment as `AnalyzeInExcel`. | Historical binding fallback when a report is present |
| `AnalyzeInExcelDataset` | Yes | `DatasetId` | Native model-only consumption. | Native direct model attribution |
| `RefreshDataset` | No | `DatasetId` | Presence of a model identifier does not create consumption. | No model consumption attribution |
| Other non-consumption operations | No | Optional | Model identifiers are retained on the event and are not consumption evidence. | No model consumption attribution |

## Distinctions recorded

- Documented native API semantics support `ViewReport` event-level model attribution.
- Observed simulator behavior is not proof of API semantics. Historical simulator payloads included `DatasetId` on extracted activity rows. That observation was not used as the authority for unverified operations.
- Supplementary historical source semantics remain separate from activity-event semantics.
- Cross-workspace model references are supported for verified `ViewReport` evidence when the identifier resolves to a canonical model.
- Event-level attribution does not create, backdate, or modify a report-model structural binding.

## Conservative unresolved behavior

Where documentation does not establish sufficient semantics, attribution remains unresolved unless a historically valid binding is available. Unresolved attribution is not evidence of non-consumption.
