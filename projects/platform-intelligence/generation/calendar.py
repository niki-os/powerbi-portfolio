"""Evidence calendar. Dates are fixed. The system clock is not consulted."""

from __future__ import annotations

from datetime import date, timedelta

START = date(2026, 4, 1)
END = date(2026, 12, 15)
ASSESSMENTS = (
    date(2026, 6, 30),
    date(2026, 7, 31),
    date(2026, 8, 31),
    date(2026, 9, 30),
    date(2026, 10, 31),
    date(2026, 11, 30),
    date(2026, 12, 15),
)
ACTIVITY_GAP = date(2026, 8, 15)


def snapshot_dates() -> list[date]:
    found = []
    day = date(2026, 4, 6)
    while day <= END:
        found.append(day)
        day += timedelta(days=7)
    for item in ASSESSMENTS:
        if item not in found:
            found.append(item)
    for item in (date(2026, 12, 1), date(2026, 12, 2)):
        if item not in found:
            found.append(item)
    return sorted(found)


def each_day(start: date = START, end: date = END):
    day = start
    while day <= end:
        yield day
        day += timedelta(days=1)


def month_windows() -> list[tuple[date, date]]:
    windows = []
    year = 2026
    for month, last in ((4, 30), (5, 31), (6, 30), (7, 31), (8, 31), (9, 30), (10, 31), (11, 30)):
        windows.append((date(year, month, 1), date(year, month, last)))
    windows.append((date(2026, 12, 1), END))
    return windows


def split_around_gaps(start: date, end: date, gaps: set[date]) -> list[tuple[date, date]]:
    windows = []
    cursor = None
    for day in each_day(start, end):
        if day in gaps:
            if cursor is not None:
                windows.append((cursor, day - timedelta(days=1)))
                cursor = None
            continue
        if cursor is None:
            cursor = day
    if cursor is not None:
        windows.append((cursor, end))
    return windows
