#!/usr/bin/env python3
"""Deterministic Harborline Supply demonstration dataset.

Seed 20251215. Generator version 1.0.0.
Standard library only. Writes sample-data CSVs and generation_manifest.json.

Business patterns come from the planning assumptions and line rules below.
Aggregates are not overwritten after the lines are built.
"""

from __future__ import annotations

import csv
import hashlib
import json
import random
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


SEED = 20251215
BUDGET_SEED = SEED + 97
GENERATOR_VERSION = "1.0.0"
AS_OF = date(2026, 11, 30)
CENT = Decimal("0.01")
RATE_QUANT = Decimal("0.0001")
MAX_DISCOUNT = Decimal("0.40")

PROJECT_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DIR = PROJECT_DIR / "sample-data"

# Line targets. 3,700 + 4,000 + 4,300 = 12,000. 2026 stops at November.
YEAR_LINES = {2024: 3700, 2025: 4000, 2026: 4300}

# Season weights. December is the light month. 2026 has no December sales.
SEASON = {
    1: 85,
    2: 88,
    3: 95,
    4: 105,
    5: 110,
    6: 108,
    7: 98,
    8: 102,
    9: 122,
    10: 108,
    11: 100,
    12: 72,
}

# Actual line mix by year, in basis points. Sums to 10,000.
REGION_BPS = {
    2024: {"REG-NE": 3100, "REG-MW": 2500, "REG-SO": 2500, "REG-WE": 1900},
    2025: {"REG-NE": 3000, "REG-MW": 2300, "REG-SO": 2800, "REG-WE": 1900},
    2026: {"REG-NE": 2900, "REG-MW": 2100, "REG-SO": 3100, "REG-WE": 1900},
}
CATEGORY_BPS = {
    2024: {"CAT-CONSUM": 4200, "CAT-SAFETY": 2400, "CAT-FURN": 1600, "CAT-TECH": 1800},
    2025: {"CAT-CONSUM": 4000, "CAT-SAFETY": 2300, "CAT-FURN": 1600, "CAT-TECH": 2100},
    2026: {"CAT-CONSUM": 3400, "CAT-SAFETY": 2000, "CAT-FURN": 1500, "CAT-TECH": 3100},
}

# Budget region mix is stable and more even than 2026 actuals.
# Midwest is planned heavier than it sells. South is planned lighter.
PLAN_REGION_BPS = {"REG-NE": 2800, "REG-MW": 2600, "REG-SO": 2500, "REG-WE": 2100}

# Planned units for a month whose season weight is 100.
# 2026 technology units use the pre-launch assortment and pre-increase cost.
PLAN_UNITS = {
    2024: {"CAT-CONSUM": 980, "CAT-SAFETY": 270, "CAT-FURN": 68, "CAT-TECH": 210},
    2025: {"CAT-CONSUM": 1060, "CAT-SAFETY": 290, "CAT-FURN": 74, "CAT-TECH": 250},
    2026: {"CAT-CONSUM": 1020, "CAT-SAFETY": 275, "CAT-FURN": 76, "CAT-TECH": 430},
}
PLAN_DISCOUNT = {
    "CAT-CONSUM": Decimal("0.0800"),
    "CAT-SAFETY": Decimal("0.0400"),
    "CAT-FURN": Decimal("0.0700"),
    "CAT-TECH": Decimal("0.0600"),
}

# The 2024 West x Technology Accessories x January cell is omitted on purpose.
MISSING_BUDGET = ("2024-01-01", "CAT-TECH", "REG-WE")

CATEGORIES = [
    ("CAT-CONSUM", "Facilities Consumables", 1),
    ("CAT-SAFETY", "Safety Equipment", 2),
    ("CAT-FURN", "Furniture", 3),
    ("CAT-TECH", "Technology Accessories", 4),
]
REGIONS = [
    ("REG-NE", "Northeast", 1),
    ("REG-MW", "Midwest", 2),
    ("REG-SO", "South", 3),
    ("REG-WE", "West", 4),
]
CHANNELS = [
    ("CH-DIRECT", "Direct", 1),
    ("CH-PARTNER", "Partner", 2),
    ("CH-ECOM", "Ecommerce", 3),
]

# list price, base unit cost, 2026 unit cost or None, launch, discontinue or None
PRODUCTS = [
    ("PRD-01", "Multi-Surface Cleaner", "CAT-CONSUM", "18.50", "11.10", None, "2024-01-01", None),
    ("PRD-02", "Glass Cleaner", "CAT-CONSUM", "9.75", "5.85", None, "2024-01-01", None),
    ("PRD-03", "Paper Towels", "CAT-CONSUM", "27.40", "16.40", None, "2024-01-01", None),
    ("PRD-04", "Trash Liners", "CAT-CONSUM", "36.00", "21.60", None, "2024-01-01", None),
    ("PRD-05", "Hand Soap", "CAT-CONSUM", "8.25", "4.95", None, "2024-01-01", None),
    ("PRD-06", "Disinfectant Wipes", "CAT-CONSUM", "15.60", "9.40", None, "2024-01-01", "2025-09-30"),
    ("PRD-07", "Safety Glasses", "CAT-SAFETY", "14.00", "6.30", None, "2024-01-01", None),
    ("PRD-08", "Work Gloves", "CAT-SAFETY", "18.50", "8.30", None, "2024-01-01", None),
    ("PRD-09", "Ear Muffs", "CAT-SAFETY", "24.00", "10.80", None, "2024-01-01", None),
    ("PRD-10", "Hard Hat", "CAT-SAFETY", "32.00", "14.40", None, "2024-01-01", None),
    ("PRD-11", "First Aid Kit", "CAT-SAFETY", "52.00", "23.40", None, "2024-01-01", None),
    ("PRD-12", "Hi-Vis Vest", "CAT-SAFETY", "21.00", "9.45", None, "2024-01-01", None),
    ("PRD-13", "Task Chair", "CAT-FURN", "325.00", "195.00", None, "2024-01-01", None),
    ("PRD-14", "Guest Chair", "CAT-FURN", "189.00", "113.40", None, "2024-01-01", None),
    ("PRD-15", "Conference Table", "CAT-FURN", "875.00", "525.00", None, "2024-01-01", None),
    ("PRD-16", "Writing Desk", "CAT-FURN", "560.00", "336.00", None, "2024-01-01", None),
    ("PRD-17", "Storage Cabinet", "CAT-FURN", "410.00", "246.00", None, "2024-01-01", None),
    ("PRD-18", "Monitor Arm", "CAT-FURN", "110.00", "66.00", None, "2024-01-01", None),
    ("PRD-19", "USB Hub", "CAT-TECH", "42.00", "22.00", "29.40", "2024-01-01", None),
    ("PRD-20", "Webcam", "CAT-TECH", "79.00", "41.00", "54.50", "2024-01-01", None),
    ("PRD-21", "Headset", "CAT-TECH", "68.00", "34.00", "46.20", "2024-01-01", None),
    ("PRD-22", "Docking Station", "CAT-TECH", "220.00", "114.00", "154.00", "2024-01-01", None),
    ("PRD-23", "Wireless Keyboard", "CAT-TECH", "49.00", "33.00", None, "2026-01-01", None),
    ("PRD-24", "Portable Monitor", "CAT-TECH", "260.00", "176.00", None, "2026-01-01", None),
]

SEGMENT_PLAN = {
    "REG-NE": [("Enterprise", 6), ("Mid-Market", 5), ("Small Business", 6), ("Public Sector", 3)],
    "REG-MW": [("Enterprise", 3), ("Mid-Market", 5), ("Small Business", 8), ("Public Sector", 4)],
    "REG-SO": [("Enterprise", 4), ("Mid-Market", 4), ("Small Business", 9), ("Public Sector", 3)],
    "REG-WE": [("Enterprise", 3), ("Mid-Market", 6), ("Small Business", 7), ("Public Sector", 4)],
}

CHANNEL_WEIGHTS = {
    "Enterprise": [("CH-DIRECT", 50), ("CH-PARTNER", 40), ("CH-ECOM", 10)],
    "Mid-Market": [("CH-DIRECT", 45), ("CH-PARTNER", 35), ("CH-ECOM", 20)],
    "Small Business": [("CH-DIRECT", 55), ("CH-PARTNER", 15), ("CH-ECOM", 30)],
    "Public Sector": [("CH-DIRECT", 25), ("CH-PARTNER", 65), ("CH-ECOM", 10)],
}
ORDER_SIZE_WEIGHTS = [(1, 10), (2, 20), (3, 35), (4, 25), (5, 10)]
QTY_RANGE = {
    "CAT-CONSUM": (5, 12),
    "CAT-SAFETY": (2, 6),
    "CAT-FURN": (1, 2),
    "CAT-TECH": (2, 6),
}
CHANNEL_DISCOUNT = {
    "CH-DIRECT": Decimal("0.0400"),
    "CH-ECOM": Decimal("0.0700"),
    "CH-PARTNER": Decimal("0.1550"),
}
CATEGORY_DISCOUNT = {
    "CAT-CONSUM": Decimal("0.0200"),
    "CAT-SAFETY": Decimal("0.0000"),
    "CAT-FURN": Decimal("0.0250"),
    "CAT-TECH": Decimal("0.0100"),
}
SEGMENT_DISCOUNT = {
    "Enterprise": Decimal("0.0150"),
    "Mid-Market": Decimal("0.0050"),
    "Small Business": Decimal("0.0000"),
    "Public Sector": Decimal("0.0350"),
}
FURNITURE_2026_DISCOUNT = Decimal("0.0900")


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def rate(value: Decimal) -> Decimal:
    return value.quantize(RATE_QUANT, rounding=ROUND_HALF_UP)


def money_str(value: Decimal) -> str:
    return f"{money(value):.2f}"


def rate_str(value: Decimal) -> str:
    return f"{rate(value):.4f}"


def date_key(day: date) -> int:
    return day.year * 10000 + day.month * 100 + day.day


def parse_day(value: str) -> date:
    year, month, day = (int(part) for part in value.split("-"))
    return date(year, month, day)


def allocate(total: int, weights: list[tuple[object, int]]) -> dict[object, int]:
    weight_sum = sum(weight for _, weight in weights)
    if total < 0 or weight_sum <= 0:
        raise ValueError("Allocation total and weights must be positive.")
    parts: list[list[object]] = []
    floor_sum = 0
    for key, weight in weights:
        exact = total * weight
        base = exact // weight_sum
        remainder = exact % weight_sum
        parts.append([key, base, remainder])
        floor_sum += base
    parts.sort(key=lambda item: (-int(item[2]), str(item[0])))
    for index in range(total - floor_sum):
        parts[index][1] = int(parts[index][1]) + 1
    return {key: int(count) for key, count, _ in parts}


def weekdays_in_month(year: int, month: int) -> list[date]:
    days: list[date] = []
    cursor = date(year, month, 1)
    while cursor.month == month:
        if cursor.weekday() < 5:
            days.append(cursor)
        cursor += timedelta(days=1)
    return days


def weighted_choice(rng: random.Random, pairs: list[tuple[str, int]]) -> str:
    keys = [key for key, _ in pairs]
    weights = [weight for _, weight in pairs]
    return rng.choices(keys, weights=weights, k=1)[0]


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, object]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def product_records() -> list[dict[str, object]]:
    records = []
    for index, row in enumerate(PRODUCTS, start=1):
        key, name, category, list_price, base_cost, cost_2026, launch, discontinue = row
        records.append(
            {
                "key": key,
                "name": name,
                "category": category,
                "list_price": Decimal(list_price),
                "base_cost": Decimal(base_cost),
                "cost_2026": Decimal(cost_2026) if cost_2026 else None,
                "launch": parse_day(launch),
                "discontinue": parse_day(discontinue) if discontinue else None,
                "sort": index,
            }
        )
    return records


def customers() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    number = 1
    for region_key, _, _ in REGIONS:
        for segment, count in SEGMENT_PLAN[region_key]:
            for _ in range(count):
                key = f"ACCT-{number:03d}"
                rows.append(
                    {
                        "CustomerKey": key,
                        "AccountName": key,
                        "Segment": segment,
                        "RegionKey": region_key,
                    }
                )
                number += 1
    if len(rows) != 80:
        raise ValueError(f"Expected 80 accounts, got {len(rows)}.")
    return rows


def unit_cost(product: dict[str, object], year: int) -> Decimal:
    if product["category"] == "CAT-TECH" and year >= 2026 and product["cost_2026"] is not None:
        return product["cost_2026"]  # type: ignore[return-value]
    return product["base_cost"]  # type: ignore[return-value]


def discount_rate(
    rng: random.Random,
    channel: str,
    category: str,
    segment: str,
    year: int,
) -> Decimal:
    value = (
        CHANNEL_DISCOUNT[channel]
        + CATEGORY_DISCOUNT[category]
        + SEGMENT_DISCOUNT[segment]
    )
    if category == "CAT-FURN" and year >= 2026:
        value += FURNITURE_2026_DISCOUNT
    value += Decimal(rng.randint(-120, 120)) / Decimal(10000)
    value = rate(value)
    if value < 0:
        return Decimal("0.0000")
    if value > MAX_DISCOUNT:
        return MAX_DISCOUNT
    return value


def build_slots() -> list[tuple[int, int, str, str]]:
    slots: list[tuple[int, int, str, str]] = []
    for year, line_total in YEAR_LINES.items():
        last_month = 11 if year == 2026 else 12
        months = allocate(line_total, [(month, SEASON[month]) for month in range(1, last_month + 1)])
        region_weights = list(REGION_BPS[year].items())
        category_weights = list(CATEGORY_BPS[year].items())
        for month in range(1, last_month + 1):
            by_region = allocate(months[month], region_weights)
            for region_key, _, _ in REGIONS:
                by_category = allocate(by_region[region_key], category_weights)
                for category_key, _, _ in CATEGORIES:
                    slots.extend((year, month, region_key, category_key) for _ in range(by_category[category_key]))
    if len(slots) != sum(YEAR_LINES.values()):
        raise ValueError("Line allocation did not match the year targets.")
    return slots


def build_sales(
    rng: random.Random,
    products: list[dict[str, object]],
    accounts: list[dict[str, str]],
) -> tuple[list[dict[str, object]], int]:
    by_region: dict[str, list[dict[str, str]]] = {key: [] for key, _, _ in REGIONS}
    for account in accounts:
        by_region[account["RegionKey"]].append(account)
    by_category: dict[str, list[dict[str, object]]] = {key: [] for key, _, _ in CATEGORIES}
    for product in products:
        by_category[str(product["category"])].append(product)

    weekday_cache = {
        (year, month): weekdays_in_month(year, month)
        for year in YEAR_LINES
        for month in range(1, 13)
    }
    grouped: dict[tuple[int, int, str], list[str]] = {}
    for year, month, region_key, category_key in build_slots():
        grouped.setdefault((year, month, region_key), []).append(category_key)

    lines: list[dict[str, object]] = []
    order_number = 0
    line_number = 0
    for year in YEAR_LINES:
        last_month = 11 if year == 2026 else 12
        for month in range(1, last_month + 1):
            for region_key, _, _ in REGIONS:
                pending = grouped.get((year, month, region_key), [])
                rng.shuffle(pending)
                while pending:
                    order_number += 1
                    size = int(min(weighted_choice(rng, ORDER_SIZE_WEIGHTS), len(pending)))
                    account = rng.choice(by_region[region_key])
                    channel = weighted_choice(rng, CHANNEL_WEIGHTS[account["Segment"]])
                    order_day = rng.choice(weekday_cache[(year, month)])
                    chosen = pending[:size]
                    del pending[:size]
                    for category_key in chosen:
                        eligible = [
                            product
                            for product in by_category[category_key]
                            if product["launch"] <= order_day
                            and (product["discontinue"] is None or order_day <= product["discontinue"])
                        ]
                        if not eligible:
                            raise ValueError(f"No eligible product for {category_key} on {order_day}.")
                        weights = []
                        for product in eligible:
                            weight = 2 if product["launch"] >= date(2026, 1, 1) else 1
                            weights.append((str(product["key"]), weight))
                        product_key = weighted_choice(rng, weights)
                        product = next(item for item in eligible if item["key"] == product_key)
                        low, high = QTY_RANGE[category_key]
                        quantity = rng.randint(low, high)
                        list_price = product["list_price"]
                        cost = unit_cost(product, year)
                        applied_rate = discount_rate(rng, channel, category_key, account["Segment"], year)
                        gross = money(Decimal(quantity) * list_price)
                        discount = money(gross * applied_rate)
                        net = gross - discount
                        cogs = money(Decimal(quantity) * cost)
                        if quantity <= 0 or list_price <= 0 or cost <= 0:
                            raise ValueError("Quantity, price, and cost must be positive.")
                        if discount < 0 or discount > gross or net < 0:
                            raise ValueError("Discount relationship is invalid.")
                        line_number += 1
                        lines.append(
                            {
                                "SalesLineId": f"LIN-{line_number:06d}",
                                "OrderId": f"ORD-{order_number:06d}",
                                "OrderDate": order_day.isoformat(),
                                "OrderDateKey": date_key(order_day),
                                "ProductKey": product_key,
                                "CustomerKey": account["CustomerKey"],
                                "RegionKey": region_key,
                                "ChannelKey": channel,
                                "Quantity": quantity,
                                "ListUnitPrice": money_str(list_price),
                                "UnitCost": money_str(cost),
                                "DiscountRate": rate_str(applied_rate),
                                "GrossSales": money_str(gross),
                                "DiscountAmount": money_str(discount),
                                "NetRevenue": money_str(net),
                                "COGS": money_str(cogs),
                            }
                        )
    return lines, order_number


def planned_price_and_cost(products: list[dict[str, object]], category: str, year: int) -> tuple[Decimal, Decimal]:
    chosen = []
    for product in products:
        if product["category"] != category:
            continue
        if product["launch"] > date(year, 12, 31):
            continue
        if product["discontinue"] is not None and product["discontinue"] < date(year, 1, 1):
            continue
        # The 2026 technology budget was locked before the two launches and the cost increase.
        if year >= 2026 and category == "CAT-TECH" and product["launch"] >= date(2026, 1, 1):
            continue
        chosen.append(product)
    if not chosen:
        raise ValueError(f"No planned products for {category} {year}.")
    price = sum((product["list_price"] for product in chosen), Decimal("0")) / Decimal(len(chosen))
    cost = sum((product["base_cost"] for product in chosen), Decimal("0")) / Decimal(len(chosen))
    return price, cost


def build_budget(products: list[dict[str, object]], rng: random.Random) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for year in (2024, 2025, 2026):
        for month in range(1, 13):
            month_start = date(year, month, 1)
            for category_key, _, _ in CATEGORIES:
                price, cost = planned_price_and_cost(products, category_key, year)
                net_unit = price * (Decimal("1") - PLAN_DISCOUNT[category_key])
                gp_unit = net_unit - cost
                if gp_unit <= 0 or net_unit <= 0:
                    raise ValueError(f"Planned margin is not positive for {category_key} {year}.")
                for region_key, _, _ in REGIONS:
                    if (month_start.isoformat(), category_key, region_key) == MISSING_BUDGET:
                        continue
                    units = (
                        Decimal(PLAN_UNITS[year][category_key])
                        * Decimal(SEASON[month])
                        / Decimal(100)
                        * Decimal(PLAN_REGION_BPS[region_key])
                        / Decimal(10000)
                    )
                    factor = Decimal(10000 + rng.randint(-100, 100)) / Decimal(10000)
                    net = money(units * net_unit * factor)
                    gp = money(net * (gp_unit / net_unit))
                    if gp > net:
                        gp = net
                    if net <= 0 or gp <= 0:
                        raise ValueError("Budget row is not a positive gross-profit plan.")
                    rows.append(
                        {
                            "MonthStart": month_start.isoformat(),
                            "MonthStartKey": date_key(month_start),
                            "CategoryKey": category_key,
                            "RegionKey": region_key,
                            "BudgetNetRevenue": money_str(net),
                            "BudgetGrossProfit": money_str(gp),
                        }
                    )
    rows.sort(key=lambda row: (row["MonthStart"], row["CategoryKey"], row["RegionKey"]))
    if len(rows) != 575:
        raise ValueError(f"Expected 575 budget rows, got {len(rows)}.")
    for index, row in enumerate(rows, start=1):
        row["BudgetId"] = f"BDG-{index:04d}"
    return rows


def manifest(files: list[str]) -> dict[str, object]:
    return {
        "generator": "data/generate_sales.py",
        "generator_version": GENERATOR_VERSION,
        "seed": SEED,
        "budget_seed": BUDGET_SEED,
        "as_of_date": AS_OF.isoformat(),
        "actuals_start": "2024-01-01",
        "actuals_end": AS_OF.isoformat(),
        "budget_start": "2024-01-01",
        "budget_end": "2026-12-01",
        "rounding": "ROUND_HALF_UP to the cent for money, and to 4 decimal places for discount rates",
        "row_counts": {},
        "checksums_sha256": {name: sha256(SAMPLE_DIR / name) for name in files},
        "intentional_edge_cases": [
            "Budget omits West x Technology Accessories x 2024-01-01 and no other month-category-region cell.",
            "No budget amount is zero.",
            "No sales have an order date after 2026-11-30. December 2026 still has budget.",
            "PRD-06 Disinfectant Wipes has no sales after 2025-09-30.",
            "PRD-23 Wireless Keyboard and PRD-24 Portable Monitor have no sales before 2026-01-01.",
        ],
        "assumptions": [
            "Harborline Supply is a fictional US distributor. Account labels are ACCT-001 through ACCT-080.",
            "Sales randomness uses Random(20251215). Budget cell noise uses Random(20251312).",
            "Each order has one date, one account, one region, and one channel. The region is the account region.",
            "2026 furniture discounts include an added 9 percentage points.",
            "2026 technology unit costs increase on the four continuing products. The two new products launch in January 2026.",
            "The 2026 technology budget uses the four continuing products at their pre-increase unit costs.",
            "Budget noise is plus or minus 1 percent and preserves a positive planned margin.",
            "Gross profit is not stored. It is net revenue minus cost of goods sold.",
        ],
    }


def write_dimensions(products: list[dict[str, object]], accounts: list[dict[str, str]]) -> None:
    write_csv(
        SAMPLE_DIR / "DimCategory.csv",
        ["CategoryKey", "CategoryName", "CategorySort"],
        [
            {"CategoryKey": key, "CategoryName": name, "CategorySort": sort}
            for key, name, sort in CATEGORIES
        ],
    )
    write_csv(
        SAMPLE_DIR / "DimRegion.csv",
        ["RegionKey", "RegionName", "RegionSort"],
        [{"RegionKey": key, "RegionName": name, "RegionSort": sort} for key, name, sort in REGIONS],
    )
    write_csv(
        SAMPLE_DIR / "DimChannel.csv",
        ["ChannelKey", "ChannelName", "ChannelSort"],
        [{"ChannelKey": key, "ChannelName": name, "ChannelSort": sort} for key, name, sort in CHANNELS],
    )
    write_csv(
        SAMPLE_DIR / "DimProduct.csv",
        [
            "ProductKey",
            "ProductName",
            "CategoryKey",
            "ListUnitPrice",
            "LaunchDate",
            "DiscontinueDate",
            "ProductSort",
        ],
        [
            {
                "ProductKey": product["key"],
                "ProductName": product["name"],
                "CategoryKey": product["category"],
                "ListUnitPrice": money_str(product["list_price"]),
                "LaunchDate": product["launch"].isoformat(),
                "DiscontinueDate": product["discontinue"].isoformat() if product["discontinue"] else "",
                "ProductSort": product["sort"],
            }
            for product in products
        ],
    )
    write_csv(
        SAMPLE_DIR / "DimCustomer.csv",
        ["CustomerKey", "AccountName", "Segment", "RegionKey"],
        accounts,
    )


def main() -> None:
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    products = product_records()
    accounts = customers()
    sales, order_count = build_sales(random.Random(SEED), products, accounts)
    budget = build_budget(products, random.Random(BUDGET_SEED))
    write_dimensions(products, accounts)
    sales_fields = [
        "SalesLineId",
        "OrderId",
        "OrderDate",
        "OrderDateKey",
        "ProductKey",
        "CustomerKey",
        "RegionKey",
        "ChannelKey",
        "Quantity",
        "ListUnitPrice",
        "UnitCost",
        "DiscountRate",
        "GrossSales",
        "DiscountAmount",
        "NetRevenue",
        "COGS",
    ]
    write_csv(SAMPLE_DIR / "FactSales.csv", sales_fields, sales)
    budget_fields = [
        "BudgetId",
        "MonthStart",
        "MonthStartKey",
        "CategoryKey",
        "RegionKey",
        "BudgetNetRevenue",
        "BudgetGrossProfit",
    ]
    # BudgetId is assigned before write. DictWriter follows budget_fields, so put BudgetId first in the row order.
    write_csv(SAMPLE_DIR / "FactBudget.csv", budget_fields, budget)
    data_files = [
        "DimCategory.csv",
        "DimChannel.csv",
        "DimCustomer.csv",
        "DimProduct.csv",
        "DimRegion.csv",
        "FactBudget.csv",
        "FactSales.csv",
    ]
    payload = manifest(data_files)
    counts = {name: sum(1 for _ in (SAMPLE_DIR / name).open(encoding="utf-8")) - 1 for name in data_files}
    payload["row_counts"] = counts
    manifest_path = SAMPLE_DIR / "generation_manifest.json"
    manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"lines={len(sales)} orders={order_count} budget={len(budget)} seed={SEED}")
    if not (10000 <= len(sales) <= 14000):
        raise SystemExit("Sales line count is outside 10,000 to 14,000.")


if __name__ == "__main__":
    main()
