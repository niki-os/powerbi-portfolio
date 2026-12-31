# Silver structural exploration guide

Transform and query the fictional metadata baseline:

```text
python -m platform_intelligence --project . --runtime runtime/de05-samples transform-silver-v2 --bronze runtime/de05-samples --baseline kinfield-metadata-acquisition-1 --output runtime/silver-v2
python -m platform_intelligence --project . --runtime runtime/de05-samples query-silver-v2 --sql "SELECT * FROM current_report_pages"
```

Useful views: `current_report_pages`, `current_report_visuals`, `visual_inventory_by_report_page`, `report_filter_inventory`, `direct_visual_field_references`, `current_semantic_model_tables`, `current_semantic_model_columns`, `current_semantic_model_measures`, `model_relationship_inventory`, `partition_inventory`, `calculation_group_inventory`, `role_inventory`, `structural_completeness`, `unsupported_constructs`, `structural_source_conflicts`.

Current-state views select the latest complete parent definition for each native format. Selection orders by Bronze `source_observation_time` when present, then evidence availability. Incomplete definitions do not replace the previous complete structure. A later-available older source observation does not supersede a newer source observation. When TMDL and TMSL both exist for the same model, both format-specific current structures remain visible.

## Report walkthrough

Sales Performance report `b1c9bc25-f508-4abe-5b3e-caf893d53fcc` (`report_key` `5a5c4d2d4e4988035b5ee137e65ab52083b96f9fb73bdaf72fdaaff62d8f0ee1`) from PBIR observation `obs-862b7c0c238b4b592a46c1b95b0248cf` standardizes five pages: `salespage000000000001` display Sales Performance order 0, `detailpage00000000002` Detail order 1, hidden `hiddenpage00000000003` order 2, tooltip `tooltippage0000000004` order 3, and drillthrough `drillpage000000000005` order 4. The sales page contains card, bar, line, table, matrix, and slicer visuals. Report filter `ReportRegion` and visual field reference `Sales.Revenue` are present. Field references remain unbound pending DE-06D. Lineage `88e3ea92789e786389455c2f7cb7763f09d8e3a767d60605b354edf2634c8a35` traces the page and visual observations to Bronze payload `6a5c8cd91cf59faff74c59d06412ed4071db7ee523b8e7d8c7e7f5c5708060e2`.

Report `e4e25f9b-c66e-4139-5b2f-880e560ba2bd` is inventory-named Report 2, not Sales Performance.

## Model walkthrough

Model 1 `a16f2a97-234f-0c76-a330-baca31659b4d` (`model_key` `1f654e57ade7c0b98a98f43ace9090b2d086f6c44a8cff7e6f122305450afa01`) from TMDL observation `obs-0b1878b747e9839c7cf68fc0ce6ed9a4` standardizes Sales, Calendar, Product, Customer, Time Intelligence, and Unknown. Sales contains calculated column `Gross Amount`. Relationship `sales-date` is active and `sales-ship-date` is inactive. Calculation group `Time Intelligence`, role `RegionReaders`, and hierarchy `Calendar` are present. Measure expressions are stored in the restricted expression table; calculated-column expression `60074117b92b83a49133f443fe731f63d29f3fd43d52c824324281f3a922c118` is one restricted reference. The same model also has a TMSL definition; current views keep TMDL and TMSL structures separate. Lineage `3df33bbd6001bd7aab254ef807c14acfd02fdbb8b77a1a396eb816bf92fe80d8` traces the TMDL observation to Bronze payload `53ed5750d8ab64cab23bf95b7826f34f0d1f68f44b4fc720917ddc1c139fd322`.

Operational Performance report `8c3a31a8-d63c-6c55-53f0-0cc6a5c14030` retains dataset `a16f2a97-234f-0c76-a330-baca31659b4d` and dataset workspace `3152c861-3637-3245-b441-7dcc35ff534e`. Formal binding resolution is DE-06D.

## Historical walkthrough

Isolated baseline `kinfield-silver-structural-validation-1` records page display renames on 2026-12-14, slicer removal, visual `cardcost00000000007` addition, measure rename from Revenue to Net Revenue without lineage continuity, and late original TMDL observation `obs-3d49ddf977c5216cfc972334524bde14` observed 2026-12-11 and available 2026-12-16. Current views keep Sales Overview, omit the removed slicer, and keep Net Revenue. The incomplete 2026-12-16 report definition does not delete previously observed pages.
