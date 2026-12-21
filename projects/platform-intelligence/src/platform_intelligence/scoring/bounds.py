"""Possible-score bounds for incomplete assessments."""

from __future__ import annotations


def weighted_bounds(contributions: list[tuple[float, float | None, str]]) -> tuple[float | None, float | None, float | None]:
    """Return lower, upper, and known contribution.

    Each item is (effective_weight, score_or_none, eligibility).
    Not-applicable items must already be excluded and weights renormalized.
    """
    if not contributions:
        return None, None, None
    lower = 0.0
    upper = 0.0
    known = 0.0
    unresolved = False
    for weight, score, eligibility in contributions:
        if eligibility == "scored":
            if score is None:
                raise ValueError("scored contribution is missing a score")
            lower += weight * score
            upper += weight * score
            known += weight * score
        else:
            unresolved = True
            lower += weight * 0.0
            upper += weight * 100.0
    if lower > upper:
        raise ValueError("lower bound exceeds upper bound")
    return lower, upper, known if not unresolved else known
