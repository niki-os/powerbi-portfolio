"""Machine-readable acquisition completeness statuses."""

from __future__ import annotations

STATUSES = {
    "complete": "Required evidence for the declared scope was committed.",
    "complete_empty": "The API returned a successful empty collection and paging finished.",
    "partial": "Some evidence was committed, but the declared scope is incomplete.",
    "failed": "The task failed and no complete evidence was committed.",
    "blocked": "A required parent did not provide a usable inventory.",
    "unavailable": "The endpoint or evidence window is unavailable. This is not an empty success.",
    "unauthorized": "Authorization or resource visibility prevented acquisition. This is not an empty success.",
    "unsupported": "The source is not supported for unattended acquisition.",
    "disabled": "An optional source is disabled for this profile.",
    "not_due": "The scheduling policy did not select the source for this evaluation time.",
    "duplicate": "The logical acquisition scope was already committed.",
}


def classify_http(status_code: int, empty: bool, complete: bool) -> str:
    if status_code in {401, 403}:
        return "unauthorized"
    if status_code == 404:
        return "unavailable"
    if status_code >= 400:
        return "failed" if not complete else "partial"
    if not complete:
        return "partial"
    return "complete_empty" if empty else "complete"
