# Validation outputs

These files are produced by `data/validate_expected_values.py`. Regenerate them with that script. Do not hand-edit the results.

| File | Contents |
| --- | --- |
| `validation-results.md` | Portfolio statistics, slices, worked examples, and the check log |
| `expected_values.json` | The same statistics in a form a later DAX test can read |
| `underlying_reference_path.json` | Synthetic daily ES and NQ anchors written by the generator |

The reference path is not a semantic-model table. `SimulatorRegime` on that file is a generator input, not a market classification.

The population for every portfolio total is the full journal with no slicer applied. Slice totals use the same definitions and should match a DAX measure filtered to the same members.
