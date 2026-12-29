"""Boundary checks for analytical contracts. These tests do not score KPIs."""

from datetime import date, timedelta


def _complete(coverage, start, end):
    cursor = start
    while cursor <= end:
        if not coverage.get(cursor.isoformat()):
            return False
        cursor += timedelta(days=1)
    return True


def test_ninety_day_window_ending_june_30_starts_april_2():
    assessment = date(2026, 6, 30)
    start = assessment - timedelta(days=89)
    assert start == date(2026, 4, 2)
    assert (assessment - date(2026, 4, 2)).days == 89
    assert (assessment - date(2026, 4, 1)).days == 90
    assert (assessment - date(2026, 3, 31)).days == 91


def test_missing_august_15_breaks_the_unused_window_for_three_assessments():
    coverage = {}
    cursor = date(2026, 4, 1)
    while cursor <= date(2026, 12, 15):
        coverage[cursor.isoformat()] = cursor != date(2026, 8, 15)
        cursor += timedelta(days=1)
    blocked = []
    for assessment in (
        date(2026, 6, 30),
        date(2026, 7, 31),
        date(2026, 8, 31),
        date(2026, 9, 30),
        date(2026, 10, 31),
        date(2026, 11, 30),
        date(2026, 12, 15),
    ):
        start = assessment - timedelta(days=89)
        if not _complete(coverage, start, assessment):
            blocked.append(assessment.isoformat())
    assert blocked == ["2026-08-31", "2026-09-30", "2026-10-31"]


def test_recovered_august_activity_is_unavailable_before_the_recovery_cutoff():
    coverage = {}
    cursor = date(2026, 4, 1)
    while cursor <= date(2026, 12, 15):
        coverage[cursor.isoformat()] = {
            "covered": True,
            "available_at": "2026-09-10T00:00:00Z" if cursor == date(2026, 8, 15) else f"{cursor.isoformat()}T23:59:59Z",
        }
        cursor += timedelta(days=1)

    def complete(start, end, cutoff):
        day = start
        while day <= end:
            row = coverage[day.isoformat()]
            if not row["covered"] or row["available_at"] > cutoff:
                return False
            day += timedelta(days=1)
        return True

    assert complete(date(2026, 8, 1), date(2026, 8, 31), "2026-09-01T00:00:00Z") is False
    assert complete(date(2026, 8, 1), date(2026, 8, 31), "2026-09-16T00:00:00Z") is True
    assert complete(date(2026, 7, 3), date(2026, 9, 30), "2026-10-01T00:00:00Z") is True


def test_concentration_cutoff_rounds_half_away_from_zero():
    import math

    assert max(1, int(math.floor(0.2 * 18 + 0.5))) == 4
