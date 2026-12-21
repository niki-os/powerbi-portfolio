"""Generic piecewise linear scoring curves."""

from __future__ import annotations

import math


class CurveError(ValueError):
    """Raised when a scoring input cannot be evaluated."""


def interpolate(value: float, curve: dict) -> float:
    if value is None or isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CurveError("scoring input must be a finite number")
    if not math.isfinite(value):
        raise CurveError("scoring input must be a finite number")
    points = curve["points"]
    first_x, first_score = points[0]
    last_x, last_score = points[-1]
    if value < first_x:
        if "below_first_point_score" in curve:
            score = float(curve["below_first_point_score"])
        else:
            score = float(first_score)
    elif value > last_x:
        score = float(last_score)
    else:
        score = float(last_score)
        for index in range(len(points) - 1):
            left_x, left_score = points[index]
            right_x, right_score = points[index + 1]
            if left_x <= value <= right_x:
                if right_x == left_x:
                    score = float(right_score)
                else:
                    fraction = (value - left_x) / (right_x - left_x)
                    score = float(left_score) + fraction * (float(right_score) - float(left_score))
                break
    if score < 0:
        return 0.0
    if score > 100:
        return 100.0
    return score


def prorate_count_curve(curve: dict, observed_days: int, full_month_days: int) -> dict:
    if full_month_days <= 0 or observed_days <= 0:
        raise CurveError("partial-month day counts must be positive")
    factor = observed_days / full_month_days
    scaled = dict(curve)
    scaled["points"] = [[point[0] * factor, point[1]] for point in curve["points"]]
    scaled["curve_id"] = f"{curve['curve_id']}_partial"
    return scaled
