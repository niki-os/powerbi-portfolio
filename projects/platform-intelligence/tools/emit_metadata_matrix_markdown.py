"""Generate the human-readable metadata acquisition matrix."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MATRIX = ROOT / "config" / "contracts" / "metadata-acquisition-matrix-1.json"
OUT = ROOT / "docs" / "engineering" / "deep-metadata-acquisition-matrix.md"


def main() -> None:
    matrix = json.loads(MATRIX.read_text(encoding="utf-8"))
    lines = [
        "# Deep metadata acquisition matrix",
        "",
        "Research date: 29 December 2026.",
        "",
        "This is the human-readable representation of `config/contracts/metadata-acquisition-matrix-1.json`. The JSON file is authoritative. The CSV is a filterable extract.",
        "",
        "Related documents: [DE-04.1A research report](DE-04.1A-metadata-discovery.md), [interface assessment](metadata-interface-assessment.md), [authority and provenance](metadata-authority-and-provenance.md).",
        "",
        "## Counting",
        "",
        matrix["counting_notes"],
        "",
        f"Attributes cataloged: {len(matrix['attributes'])}. Proposed sources: {len(matrix['proposed_sources'])}.",
        "",
        "Unknown, unresolved, unsupported, and not-investigated values are explicit. Empty fields are not used.",
        "",
        "## Proposed sources",
        "",
        "| Proposed source | Interface | Service principal | Status |",
        "| --- | --- | --- | --- |",
    ]
    for source in matrix["proposed_sources"]:
        lines.append(
            f"| `{source['id']}` | {source['interface']} | {source['service_principal_compatibility']} | proposed |"
        )
    lines += [
        "",
        "## Attributes",
        "",
        "| Attribute | Domain | Primary source | Direct/derived | Current extractor | Priority | Phase | SP | Confidence |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in matrix["attributes"]:
        lines.append(
            "| `{id}` | {metadata_domain} | `{primary_source_id}` | {direct_versus_derived} | {current_extractor_coverage} | {implementation_priority} | {recommended_future_implementation_phase} | {service_principal_compatibility} | {confidence_level} |".format(
                **item
            )
        )
    lines += [
        "",
        "## How to read current coverage",
        "",
        "- `acquired`: current executable acquisition requests or returns the attribute in the implemented path.",
        "- `acquired_if_returned`: Bronze would preserve the attribute if the live or simulated payload includes it, but current demonstration payloads often omit it.",
        "- `not_requested`: the implemented scanner source does not currently request the optional flag required for the attribute.",
        "- `not_implemented`: the acquisition interface is proposed or cataloged but not executed.",
        "- `not_applicable`: the attribute is unsupported or derived and is not an acquisition target in this phase.",
        "",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
