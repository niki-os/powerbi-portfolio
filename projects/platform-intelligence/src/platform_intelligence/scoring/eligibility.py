"""Map analytical evidence status to scoring eligibility."""

from __future__ import annotations


def scoring_eligibility(row: dict) -> str:
    status = row.get("evidence_status")
    if status == "not_applicable":
        return "not_applicable"
    if status == "unavailable":
        return "unavailable"
    if status == "insufficient":
        return "insufficient_evidence"
    if status == "available" and row.get("official_eligible"):
        return "scored"
    if status == "available" and not row.get("official_eligible"):
        return "insufficient_evidence"
    return "unavailable"
