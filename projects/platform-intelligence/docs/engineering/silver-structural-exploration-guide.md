# Silver structural exploration guide

Transform and query the fictional metadata baseline:

```text
python -m platform_intelligence --project . --runtime runtime/de05-samples transform-silver-v2 --bronze runtime/de05-samples --baseline kinfield-metadata-acquisition-1 --output runtime/silver-v2
python -m platform_intelligence --project . --runtime runtime/de05-samples query-silver-v2 --sql "SELECT * FROM current_report_pages"
```

Useful views: `current_report_pages`, `current_report_visuals`, `visual_inventory_by_report_page`, `report_filter_inventory`, `direct_visual_field_references`, `current_semantic_model_tables`, `current_semantic_model_columns`, `current_semantic_model_measures`, `model_relationship_inventory`, `partition_inventory`, `calculation_group_inventory`, `role_inventory`, `structural_completeness`, `unsupported_constructs`, `structural_source_conflicts`.

## Report walkthrough

Report `e4e25f9b-c66e-4139-5b2f-880e560ba2bd` from observation `obs-45a970e724b7a5aa99503921eedf5f93` standardizes five PBIR pages, including hidden `hiddenpage00000000003`, tooltip `tooltippage0000000004`, and drillthrough `drillpage000000000005`. The sales page contains card, bar, line, table, matrix, and slicer visuals. Report filter `ReportRegion` and visual field reference `Sales.Revenue` are present. Field references remain unbound pending DE-06D.

## Model walkthrough

Model `a16f2a97-234f-0c76-a330-baca31659b4d` from observation `obs-0b1878b747e9839c7cf68fc0ce6ed9a4` standardizes Sales, Calendar, Product, Customer, and Time Intelligence. Sales contains calculated column `Gross Amount`. Relationship `sales-date` is active and `sales-ship-date` is inactive. Calculation group `Time Intelligence`, role `RegionReaders`, and hierarchy `Calendar` are present. Measure expressions are stored in the restricted expression table.

Operational Performance remains a cross-workspace report reference. Formal binding resolution is DE-06D.
