# Silver report structure implementation

## Formats

PBIR and PBIR-Legacy use distinct adapters.

PBIR reads `definition/pages/pages.json`, `definition/pages/{page}/page.json`, `definition/pages/{page}/visuals/{visual}/visual.json`, and `definition/report.json`. Page identity uses the native page `name`. Display names are attributes.

PBIR-Legacy reads `report.json` sections and visual containers. Legacy visual configuration stored as JSON text is decoded locally. Format-specific limitations are recorded on `parser_outcome`.

## Standardized objects

- `report_page` / `report_page_observation`
- `report_visual` / `report_visual_observation`
- `report_filter`
- `report_sort`
- `report_bookmark`
- `report_visual_field_reference`
- `report_definition_observation`

Slicers are standardized as visuals. Field references remain direct structural references with `resolution_status = preserved_unbound`. Binding resolution is DE-06D.

## Page types

Hidden pages are identified from native `visibility = HiddenInViewMode`. Tooltip and drillthrough pages are identified from native `type`, not from display names. The approved page observation schema stores visibility, order, and canvas size. Native page type is retained in the source definition and parser coverage notes.

## Limitations

Unknown PBIR parts such as `definition/unknownPart.json` are retained as unsupported constructs. Incomplete or unauthorized definitions do not create empty page inventories. Bookmarks are standardized when present; the acquired fictional PBIR bookmarks part is empty, so `report_bookmark` is schema-only on the metadata baseline.
