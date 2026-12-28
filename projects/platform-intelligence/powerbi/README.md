# Platform Intelligence Power BI model

This folder documents the PBIP semantic model. The seven report pages are not authored yet.

## Generate the data

From `projects/platform-intelligence`, after Gold analytical and scoring outputs exist:

```text
python powerbi/export_gold.py --analytics %TEMP%\kinfield-analytics-v2 --export sample-data
```

The export writes CSV files and `sample-data/export-manifest.json`. The manifest records row counts and SHA-256 checksums. Do not edit the calculated CSV values by hand.

## Open the project

1. Open `PlatformIntelligence.pbip` in Power BI Desktop.
2. Set the `DataFolder` parameter to the local `sample-data` folder, including a trailing slash.
3. Refresh the model.
4. The committed `DataFolder` value is the public placeholder `C:/path/to/powerbi-portfolio/projects/platform-intelligence/sample-data/`.

The Scorecard and six subject pages use the shared presentation standard in `powerbi/subject-page-design.md`. Official scores are stored results. Scenario measures are separate and do not replace them. Inventory Hygiene diagnostic tables and measures are documented in `docs/inventory-hygiene-architecture.md` and `docs/inventory-hygiene-measures.md`.

## Default assessment

An unfiltered official measure uses 15 December 2026. Selecting two or more assessments returns blank for measures that need one assessment. The default historical trend uses one version per date. Restated August is the default August point. Original August remains selectable.
