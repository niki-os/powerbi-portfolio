# Demonstration profiles

## Core

`config/profiles/core.json` is the default profile. It enables the supported unattended foundation and current supplementary evidence. Preview Fabric Admin Items and Preview Unused Artifacts remain disabled.

Core execution does not require Preview APIs.

## Extended

`config/profiles/extended.json` uses the same fictional tenant state and explicitly enables:

- `fabric.admin_items`
- `powerbi.admin_unused_artifacts`

Extended acquisition does not change analytical definitions. Preview Unused Artifacts does not replace the consumption-based inactivity methodology.

## Observed comparison

Scenario M executed both profiles against the same generated tenant. Extended added the two Preview sources. Both runs reported `partial_success` because restricted workspace resources remained unauthorized. Analytical scores were not compared.

An injected Preview failure in the Extended profile did not stop Core capacity acquisition.
