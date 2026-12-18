"""Demonstration expenditure. Amounts are fictional whole dollars, not Microsoft prices."""

from __future__ import annotations


FULL_LICENSE = 2400
CAPACITY_AMOUNT = {
    "cap-finance": 800,
    "cap-operations": 500,
    "cap-commercial": 300,
    "cap-platform": 450,
}


def _partial(amount: int, days: int, month_days: int) -> int:
    return amount * days // month_days


def build_financial(world: dict, policy: dict) -> dict[str, dict]:
    license_rows = []
    capacity_rows = []
    periods = ((4, 30), (5, 31), (6, 30), (7, 31), (8, 31), (9, 30), (10, 31), (11, 30), (12, 15))
    for month, last in periods:
        start = f"2026-{month:02d}-01"
        end = f"2026-{month:02d}-{last:02d}"
        amount = FULL_LICENSE if month < 12 else _partial(FULL_LICENSE, policy["observed_days_december"], policy["full_month_days_december"])
        license_rows.append({"amount_demonstration_dollars": amount, "period_end": end, "period_start": start})
        for capacity in world["capacities"]:
            if capacity["key"] == "cap-commercial" and month == 12:
                continue
            capacity_amount = CAPACITY_AMOUNT[capacity["key"]]
            if month == 12:
                capacity_amount = _partial(capacity_amount, policy["observed_days_december"], policy["full_month_days_december"])
            capacity_rows.append(
                {
                    "amount_demonstration_dollars": capacity_amount,
                    "capacity_id": capacity["id"],
                    "period_end": end,
                    "period_start": start,
                }
            )
    return {
        "license_expenditure.json": {
            "classification": "supplementary_financial",
            "contract": "original_demonstration",
            "records": license_rows,
            "source_id": "supplementary.license_expenditure",
        },
        "capacity_expenditure.json": {
            "classification": "supplementary_financial",
            "contract": "original_demonstration",
            "records": capacity_rows,
            "source_id": "supplementary.capacity_expenditure",
        },
    }
