# DE-04P initial engineering portfolio publication

## Scope

DE-04P publishes the completed DE-01 through DE-04 engineering foundation as a public case study. It does not start DE-05, change ingestion behavior, or publish the unfinished Platform Observability report.

## Design decisions

- The engineering framework is the product of this release.
- The homepage uses one Selected Work section with four linked projects.
- Interactive demonstrations replay sanitized recorded evidence. The Python implementation remains authoritative.
- Public metrics are taken from committed evidence or from the recorded workspace comparison.
- The representative Core scenario used demonstration scanner batch size 2. The published CLI uses the catalog batch size 100, so request counts can differ.

## Release strategy

Publication work was done in an isolated worktree on `release/de-04p-portfolio`, created from `feature/platform-intelligence` at `c8fde6d`. The primary checkout and its unrelated dirty report, semantic model, executive-sales, and trading files were left untouched.

The release excludes the unfinished Power BI report, semantic model, and PBIP from the published tree. Those files remain on the engineering feature branch for later work. The published tree includes the Python engineering implementation that the case study links to.

## Results

Local website validation passed for the homepage, case study interactions, catalog filtering, and existing case studies. DE-04 scenarios A-S passed again in the release worktree. Live publication depends on repository authentication and GitHub Pages deployment.
