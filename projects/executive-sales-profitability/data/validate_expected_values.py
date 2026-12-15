#!/usr/bin/env python3
"""Independent expected values for the Harborline Supply dataset.

This script does not import the generator. It reads the CSVs, recomputes
financial identities with Decimal, and writes the Prompt 18 contract.

    python data/validate_expected_values.py
"""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DIR = PROJECT_DIR / "sample-data"
VALIDATION_DIR = PROJECT_DIR / "validation"
CENT = Decimal("0.01")
HUNDRED = Decimal("100")
AS_OF = date(2026, 11, 30)
YTD_2026 = (date(2026, 1, 1), AS_OF)
YTD_2025 = (date(2025, 1, 1), date(2025, 11, 30))

FAILURES: list[str] = []


def fail(message: str) -> None:
    FAILURES.append(message)


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def parse_day(value: str) -> date:
    year, month, day = (int(part) for part in value.split("-"))
    return date(year, month, day)


def month_start(year: int, month: int) -> date:
    return date(year, month, 1)


def months_in(start: date, end: date) -> list[date]:
    cursor = month_start(start.year, start.month)
    months: list[date] = []
    while cursor <= end:
        months.append(cursor)
        cursor = month_start(cursor.year + 1, 1) if cursor.month == 12 else month_start(cursor.year, cursor.month + 1)
    return months


def all_budget_months() -> list[date]:
    return [month_start(year, month) for year in (2024, 2025, 2026) for month in range(1, 13)]


def read_csv(name: str) -> list[dict[str, str]]:
    with (SAMPLE_DIR / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dec(value: str) -> Decimal:
    return Decimal(value)


def blank_actual() -> dict[str, object]:
    return {
        "gross_sales": None,
        "discounts": None,
        "net_revenue": None,
        "cogs": None,
        "gross_profit": None,
        "quantity": None,
        "order_count": None,
        "gross_margin": None,
        "discount_rate": None,
        "average_order_value": None,
        "unit_cost": None,
    }


def summarize(rows: list[dict[str, object]]) -> dict[str, object]:
    if not rows:
        return blank_actual()
    gross = sum((row["gross"] for row in rows), Decimal("0"))
    discounts = sum((row["discount"] for row in rows), Decimal("0"))
    net = sum((row["net"] for row in rows), Decimal("0"))
    cogs = sum((row["cogs"] for row in rows), Decimal("0"))
    quantity = sum(int(row["quantity"]) for row in rows)
    orders = len({row["order"] for row in rows})
    profit = net - cogs
    return {
        "gross_sales": gross,
        "discounts": discounts,
        "net_revenue": net,
        "cogs": cogs,
        "gross_profit": profit,
        "quantity": quantity,
        "order_count": orders,
        "gross_margin": profit / net if net != 0 else None,
        "discount_rate": discounts / gross if gross != 0 else None,
        "average_order_value": net / Decimal(orders) if orders else None,
        "unit_cost": cogs / Decimal(quantity) if quantity else None,
    }


def pp(current: Decimal | None, baseline: Decimal | None) -> Decimal | None:
    if current is None or baseline is None:
        return None
    return (current - baseline) * HUNDRED


def change(current: Decimal | None, prior: Decimal | None) -> Decimal | None:
    if current is None or prior is None:
        return None
    return current - prior


def change_pct(current: Decimal | None, prior: Decimal | None) -> Decimal | None:
    if current is None or prior is None or prior == 0:
        return None
    return (current - prior) / prior


def hand_worked() -> None:
    """Tiny cases that lock rounding and percentage-point scaling."""
    gross = Decimal("19.99")
    discount = money(gross * Decimal("0.075"))
    net = gross - discount
    profit = net - Decimal("8.00")
    if discount != Decimal("1.50") or net != Decimal("18.49") or profit != Decimal("10.49"):
        fail(f"Hand example A failed: discount {discount}, net {net}, profit {profit}.")
    if money(Decimal("0.005")) != Decimal("0.01"):
        fail("Hand example B failed: 0.005 did not round half up to 0.01.")
    line_gross = Decimal(4) * Decimal("10.00")
    line_discount = money(line_gross * Decimal("0.125"))
    line_net = line_gross - line_discount
    line_cogs = Decimal(4) * Decimal("6.00")
    line_profit = line_net - line_cogs
    if (line_gross, line_discount, line_net, line_cogs, line_profit) != (
        Decimal("40.00"),
        Decimal("5.00"),
        Decimal("35.00"),
        Decimal("24.00"),
        Decimal("11.00"),
    ):
        fail("Hand example C failed the quantity, price, discount, and cost identity.")
    if pp(Decimal("0.42"), Decimal("0.40")) != Decimal("2"):
        fail("Positive percentage-point example failed.")
    if pp(Decimal("0.38"), Decimal("0.40")) != Decimal("-2"):
        fail("Negative percentage-point example failed.")
    if pp(Decimal("0.40"), Decimal("0.40")) != Decimal("0"):
        fail("Zero percentage-point example failed.")
    if pp(None, Decimal("0.40")) is not None:
        fail("Blank percentage-point example failed.")
    bridge_start = Decimal("100.00")
    rebuilt = bridge_start + Decimal("30.00") + Decimal("-12.00") + Decimal("-8.00")
    if rebuilt != Decimal("110.00"):
        fail("Hand example bridge identity failed.")


def require_columns(name: str, rows: list[dict[str, str]], columns: list[str]) -> None:
    if not rows:
        fail(f"{name} has no rows.")
        return
    actual = list(rows[0].keys())
    if actual != columns:
        fail(f"{name} columns {actual} do not match {columns}.")


def load() -> dict[str, object]:
    tables = {
        "category": read_csv("DimCategory.csv"),
        "channel": read_csv("DimChannel.csv"),
        "customer": read_csv("DimCustomer.csv"),
        "product": read_csv("DimProduct.csv"),
        "region": read_csv("DimRegion.csv"),
        "budget": read_csv("FactBudget.csv"),
        "sales": read_csv("FactSales.csv"),
    }
    require_columns("DimCategory", tables["category"], ["CategoryKey", "CategoryName", "CategorySort"])
    require_columns("DimChannel", tables["channel"], ["ChannelKey", "ChannelName", "ChannelSort"])
    require_columns("DimCustomer", tables["customer"], ["CustomerKey", "AccountName", "Segment", "RegionKey"])
    require_columns(
        "DimProduct",
        tables["product"],
        ["ProductKey", "ProductName", "CategoryKey", "ListUnitPrice", "LaunchDate", "DiscontinueDate", "ProductSort"],
    )
    require_columns("DimRegion", tables["region"], ["RegionKey", "RegionName", "RegionSort"])
    require_columns(
        "FactBudget",
        tables["budget"],
        ["BudgetId", "MonthStart", "MonthStartKey", "CategoryKey", "RegionKey", "BudgetNetRevenue", "BudgetGrossProfit"],
    )
    require_columns(
        "FactSales",
        tables["sales"],
        [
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
        ],
    )
    return tables


def unique(name: str, rows: list[dict[str, str]], column: str) -> None:
    values = [row[column] for row in rows]
    if len(values) != len(set(values)):
        fail(f"{name}.{column} is not unique.")


def key_set(rows: list[dict[str, str]], column: str) -> set[str]:
    return {row[column] for row in rows}


def by_name(rows: list[dict[str, str]], name_column: str, key_column: str) -> dict[str, str]:
    return {row[name_column]: row[key_column] for row in rows}


def validate_integrity(tables: dict[str, object]) -> dict[str, object]:
    categories = tables["category"]
    channels = tables["channel"]
    customers = tables["customer"]
    products = tables["product"]
    regions = tables["region"]
    budget_rows = tables["budget"]
    sales_rows = tables["sales"]
    unique("DimCategory", categories, "CategoryKey")
    unique("DimChannel", channels, "ChannelKey")
    unique("DimCustomer", customers, "CustomerKey")
    unique("DimProduct", products, "ProductKey")
    unique("DimRegion", regions, "RegionKey")
    unique("FactBudget", budget_rows, "BudgetId")
    unique("FactSales", sales_rows, "SalesLineId")

    category_ids = key_set(categories, "CategoryKey")
    channel_ids = key_set(channels, "ChannelKey")
    customer_ids = key_set(customers, "CustomerKey")
    product_ids = key_set(products, "ProductKey")
    region_ids = key_set(regions, "RegionKey")
    category_of = {row["ProductKey"]: row["CategoryKey"] for row in products}
    region_of = {row["CustomerKey"]: row["RegionKey"] for row in customers}
    segment_of = {row["CustomerKey"]: row["Segment"] for row in customers}
    list_price_of = {row["ProductKey"]: dec(row["ListUnitPrice"]) for row in products}
    launch_of = {row["ProductKey"]: parse_day(row["LaunchDate"]) for row in products}
    discontinue_of = {
        row["ProductKey"]: parse_day(row["DiscontinueDate"]) if row["DiscontinueDate"] else None for row in products
    }

    if len(customers) != 80:
        fail(f"Expected 80 customers, found {len(customers)}.")
    if len(products) != 24 or len(categories) != 4 or len(regions) != 4 or len(channels) != 3:
        fail("Dimension grain is not 24 products, 4 categories, 4 regions, and 3 channels.")
    for row in customers:
        if row["AccountName"] != row["CustomerKey"] or not row["CustomerKey"].startswith("ACCT-"):
            fail(f"Account label is not a generic key: {row['CustomerKey']}.")
        if row["Segment"] not in {"Enterprise", "Mid-Market", "Small Business", "Public Sector"}:
            fail(f"Unexpected segment on {row['CustomerKey']}.")
        if "@" in row["AccountName"]:
            fail("Customer file contains an email-like value.")

    lines: list[dict[str, object]] = []
    orders: dict[str, set[tuple[str, str, str, str]]] = {}
    for row in sales_rows:
        for foreign, pool, label in (
            (row["ProductKey"], product_ids, "product"),
            (row["CustomerKey"], customer_ids, "customer"),
            (row["RegionKey"], region_ids, "region"),
            (row["ChannelKey"], channel_ids, "channel"),
        ):
            if foreign not in pool:
                fail(f"Sales line {row['SalesLineId']} has an unknown {label} {foreign}.")
        if category_of.get(row["ProductKey"]) not in category_ids:
            fail(f"Product {row['ProductKey']} has no category.")
        order_day = parse_day(row["OrderDate"])
        if int(row["OrderDateKey"]) != order_day.year * 10000 + order_day.month * 100 + order_day.day:
            fail(f"Order date key does not match {row['OrderDate']}.")
        if order_day < date(2024, 1, 1) or order_day > AS_OF:
            fail(f"Sales date {order_day.isoformat()} is outside 2024-01-01 through 2026-11-30.")
        launch = launch_of[row["ProductKey"]]
        discontinue = discontinue_of[row["ProductKey"]]
        if order_day < launch:
            fail(f"{row['ProductKey']} sold before launch on {order_day.isoformat()}.")
        if discontinue is not None and order_day > discontinue:
            fail(f"{row['ProductKey']} sold after discontinuation on {order_day.isoformat()}.")
        quantity = int(row["Quantity"])
        list_price = dec(row["ListUnitPrice"])
        unit_cost = dec(row["UnitCost"])
        applied_rate = dec(row["DiscountRate"])
        gross = dec(row["GrossSales"])
        discount = dec(row["DiscountAmount"])
        net = dec(row["NetRevenue"])
        cogs = dec(row["COGS"])
        if quantity <= 0 or list_price <= 0 or unit_cost <= 0:
            fail(f"Non-positive quantity, price, or cost on {row['SalesLineId']}.")
        if applied_rate < 0 or applied_rate > Decimal("0.40"):
            fail(f"Discount rate out of range on {row['SalesLineId']}.")
        if list_price != list_price_of[row["ProductKey"]]:
            fail(f"Line price does not match the product price on {row['SalesLineId']}.")
        if gross != quantity * list_price:
            fail(f"Gross sales identity failed on {row['SalesLineId']}.")
        if discount != money(gross * applied_rate):
            fail(f"Discount rounding failed on {row['SalesLineId']}.")
        if net != gross - discount or cogs != quantity * unit_cost:
            fail(f"Net revenue or cost identity failed on {row['SalesLineId']}.")
        if discount > gross or net < 0:
            fail(f"Impossible discount relationship on {row['SalesLineId']}.")
        for amount in (gross, discount, net, cogs, list_price, unit_cost):
            if amount != money(amount):
                fail(f"Money field is not cent-precision on {row['SalesLineId']}.")
        if region_of[row["CustomerKey"]] != row["RegionKey"]:
            fail(f"Order region does not match the account region on {row['SalesLineId']}.")
        orders.setdefault(row["OrderId"], set()).add((row["OrderDate"], row["CustomerKey"], row["RegionKey"], row["ChannelKey"]))
        lines.append(
            {
                "line": row["SalesLineId"],
                "order": row["OrderId"],
                "date": order_day,
                "product": row["ProductKey"],
                "category": category_of[row["ProductKey"]],
                "customer": row["CustomerKey"],
                "segment": segment_of[row["CustomerKey"]],
                "region": row["RegionKey"],
                "channel": row["ChannelKey"],
                "quantity": quantity,
                "gross": gross,
                "discount": discount,
                "net": net,
                "cogs": cogs,
                "unit_cost": unit_cost,
            }
        )
    split_orders = [order for order, headers in orders.items() if len(headers) != 1]
    if split_orders:
        fail(f"{len(split_orders)} orders have more than one date, account, region, or channel.")
    if not (10000 <= len(lines) <= 14000):
        fail(f"Line count {len(lines)} is outside 10,000 to 14,000.")
    if not (3500 <= len(orders) <= 4500):
        fail(f"Order count {len(orders)} is not approximately 4,000.")
    lines_per_order: dict[str, int] = {}
    for line in lines:
        order_id = str(line["order"])
        lines_per_order[order_id] = lines_per_order.get(order_id, 0) + 1
    if not any(count > 1 for count in lines_per_order.values()):
        fail("No order has more than one line.")

    budget: dict[tuple[str, str, str], dict[str, Decimal]] = {}
    grain: set[tuple[str, str, str]] = set()
    for row in budget_rows:
        for foreign, pool, label in (
            (row["CategoryKey"], category_ids, "category"),
            (row["RegionKey"], region_ids, "region"),
        ):
            if foreign not in pool:
                fail(f"Budget {row['BudgetId']} has an unknown {label}.")
        start = parse_day(row["MonthStart"])
        if start.day != 1:
            fail(f"Budget month {row['MonthStart']} is not the first of the month.")
        if int(row["MonthStartKey"]) != start.year * 10000 + start.month * 100 + 1:
            fail(f"Budget date key does not match {row['MonthStart']}.")
        net = dec(row["BudgetNetRevenue"])
        profit = dec(row["BudgetGrossProfit"])
        if net != money(net) or profit != money(profit):
            fail(f"Budget money is not cent-precision on {row['BudgetId']}.")
        if net == 0 or profit == 0:
            fail(f"Budget row {row['BudgetId']} is zero. Zero is a stored value, and this file should not contain one.")
        if net < 0 or profit < 0 or profit > net:
            fail(f"Budget row {row['BudgetId']} is not a positive gross-profit plan.")
        key = (row["MonthStart"], row["CategoryKey"], row["RegionKey"])
        if key in grain:
            fail(f"Duplicate budget grain {key}.")
        grain.add(key)
        budget[key] = {"net": net, "profit": profit}

    expected_grid = {
        (day.isoformat(), category, region)
        for day in all_budget_months()
        for category in category_ids
        for region in region_ids
    }
    if len(expected_grid) != 576:
        fail(f"Expected grid is {len(expected_grid)}, not 576.")
    missing = sorted(expected_grid - grain)
    extra = sorted(grain - expected_grid)
    if extra:
        fail(f"Unexpected budget keys: {extra[:5]}.")
    if len(budget_rows) != 575 or len(missing) != 1:
        fail(f"Budget coverage is {len(budget_rows)} rows and {len(missing)} missing keys.")
    category_name = {row["CategoryKey"]: row["CategoryName"] for row in categories}
    region_name = {row["RegionKey"]: row["RegionName"] for row in regions}
    if len(missing) == 1:
        month, category, region = missing[0]
        if not (month == "2024-01-01" and category_name[category] == "Technology Accessories" and region_name[region] == "West"):
            fail(f"The missing budget cell is {missing[0]}, not West x Technology Accessories x January 2024.")

    names = {
        "category": by_name(categories, "CategoryName", "CategoryKey"),
        "region": by_name(regions, "RegionName", "RegionKey"),
        "channel": by_name(channels, "ChannelName", "ChannelKey"),
    }
    discontinued = [row for row in products if row["DiscontinueDate"]]
    launched = [row for row in products if row["LaunchDate"] == "2026-01-01"]
    if len(discontinued) != 1 or discontinued[0]["DiscontinueDate"] != "2025-09-30":
        fail("Expected one product discontinued on 2025-09-30.")
    if len(launched) != 2:
        fail("Expected two products launched on 2026-01-01.")
    tech = names["category"]["Technology Accessories"]
    continuing = [
        row["ProductKey"]
        for row in products
        if row["CategoryKey"] == tech and parse_day(row["LaunchDate"]) < date(2026, 1, 1)
    ]
    for product_key in continuing:
        costs_2025 = {line["unit_cost"] for line in lines if line["product"] == product_key and line["date"].year == 2025}
        costs_2026 = {line["unit_cost"] for line in lines if line["product"] == product_key and line["date"].year == 2026}
        if len(costs_2025) != 1 or len(costs_2026) != 1 or max(costs_2026) <= max(costs_2025):
            fail(f"{product_key} does not show a higher 2026 unit cost than 2025.")

    return {
        "lines": lines,
        "budget": budget,
        "names": names,
        "orders": len(orders),
        "discontinued": discontinued[0]["ProductKey"] if discontinued else None,
        "launched": [row["ProductKey"] for row in launched],
        "missing": missing[0] if missing else None,
        "full_history_product": "PRD-01",
    }


def select_lines(lines: list[dict[str, object]], spec: dict[str, object]) -> list[dict[str, object]]:
    regions = spec.get("regions")
    categories = spec.get("categories")
    chosen = []
    for line in lines:
        if spec.get("start") and line["date"] < spec["start"]:
            continue
        if spec.get("end") and line["date"] > spec["end"]:
            continue
        if regions is not None and line["region"] not in regions:
            continue
        if categories is not None and line["category"] not in categories:
            continue
        if spec.get("channel") and line["channel"] != spec["channel"]:
            continue
        if spec.get("product") and line["product"] != spec["product"]:
            continue
        if spec.get("customer") and line["customer"] != spec["customer"]:
            continue
        if spec.get("segment") and line["segment"] != spec["segment"]:
            continue
        chosen.append(line)
    return chosen


def budget_view(budget: dict[tuple[str, str, str], dict[str, Decimal]], spec: dict[str, object]) -> dict[str, object]:
    if not spec.get("grain_supported", False):
        return {"class": "unsupported_grain"}
    months = spec["budget_months"]
    regions = spec["regions"]
    categories = spec["categories"]
    expected = [(day.isoformat(), category, region) for day in months for category in categories for region in regions]
    available_keys = [key for key in expected if key in budget]
    missing = [key for key in expected if key not in budget]
    available_net = sum((budget[key]["net"] for key in available_keys), Decimal("0")) if available_keys else None
    available_profit = sum((budget[key]["profit"] for key in available_keys), Decimal("0")) if available_keys else None
    complete = len(missing) == 0 and len(expected) > 0
    return {
        "class": "complete" if complete else "incomplete_coverage",
        "expected_cells": len(expected),
        "available_cells": len(available_keys),
        "missing_keys": ["|".join(key) for key in missing],
        "available_net_revenue": available_net,
        "available_gross_profit": available_profit,
        "available_gross_margin": available_profit / available_net if available_net not in (None, 0) else None,
        "complete": complete,
    }


def semantic(actual: dict[str, object], budget_result: dict[str, object]) -> dict[str, object]:
    unsupported = budget_result["class"] == "unsupported_grain"
    complete = budget_result.get("complete", False)
    actual_net = actual["net_revenue"]
    actual_profit = actual["gross_profit"]
    actual_margin = actual["gross_margin"]
    budget_net = budget_result.get("available_net_revenue") if complete else None
    budget_profit = budget_result.get("available_gross_profit") if complete else None
    budget_margin = budget_result.get("available_gross_margin") if complete else None
    has_actual = actual_net is not None
    comparable = complete and has_actual and budget_net not in (None, 0)
    variance = actual_net - budget_net if comparable else None
    profit_variance = actual_profit - budget_profit if comparable and budget_profit is not None else None
    return {
        "budget_class": budget_result["class"],
        "budget_is_complete": None if unsupported else complete,
        "budget_cells_expected": None if unsupported else budget_result["expected_cells"],
        "budget_cells_available": None if unsupported else budget_result["available_cells"],
        "budget_completeness": None
        if unsupported or budget_result["expected_cells"] == 0
        else Decimal(budget_result["available_cells"]) / Decimal(budget_result["expected_cells"]),
        "available_budget_net_revenue": None if unsupported else budget_result.get("available_net_revenue"),
        "available_budget_gross_profit": None if unsupported else budget_result.get("available_gross_profit"),
        "budget_net_revenue": budget_net,
        "budget_gross_profit": budget_profit,
        "budget_gross_margin": budget_margin,
        "revenue_variance": variance,
        "revenue_variance_pct": variance / budget_net if variance is not None else None,
        "gross_profit_variance": profit_variance,
        "gross_profit_variance_pct": profit_variance / budget_profit if profit_variance is not None and budget_profit not in (None, 0) else None,
        "revenue_attainment": actual_net / budget_net if comparable else None,
        "gross_profit_attainment": actual_profit / budget_profit if comparable and budget_profit not in (None, 0) else None,
        "margin_variance_vs_budget_pp": pp(actual_margin, budget_margin) if comparable else None,
    }


def comparison(current: dict[str, object], prior: dict[str, object] | None) -> dict[str, object]:
    if prior is None:
        return {}
    return {
        "prior_actual": prior,
        "revenue_change": change(current["net_revenue"], prior["net_revenue"]),
        "revenue_change_pct": change_pct(current["net_revenue"], prior["net_revenue"]),
        "gross_profit_change": change(current["gross_profit"], prior["gross_profit"]),
        "gross_profit_change_pct": change_pct(current["gross_profit"], prior["gross_profit"]),
        "margin_variance_vs_prior_pp": pp(current["gross_margin"], prior["gross_margin"]),
        "discount_rate_change_pp": pp(current["discount_rate"], prior["discount_rate"]),
        "unit_cost_change": change(current["unit_cost"], prior["unit_cost"]),
    }


def bridge(current: dict[str, object], prior: dict[str, object]) -> dict[str, object] | None:
    if current["gross_profit"] is None or prior["gross_profit"] is None:
        return None
    gross_change = current["gross_sales"] - prior["gross_sales"]
    discount_effect = prior["discounts"] - current["discounts"]
    cogs_effect = prior["cogs"] - current["cogs"]
    rebuilt = prior["gross_profit"] + gross_change + discount_effect + cogs_effect
    if rebuilt != current["gross_profit"]:
        fail(f"Gross profit bridge does not reconcile: {rebuilt} versus {current['gross_profit']}.")
    return {
        "prior_gross_profit": prior["gross_profit"],
        "gross_sales_change": gross_change,
        "discount_effect": discount_effect,
        "cogs_effect": cogs_effect,
        "current_gross_profit": current["gross_profit"],
        "reconciled": True,
    }


def build_slice(
    lines: list[dict[str, object]],
    budget: dict[tuple[str, str, str], dict[str, Decimal]],
    spec: dict[str, object],
) -> dict[str, object]:
    actual = summarize(select_lines(lines, spec))
    prior = None
    if spec.get("prior_start"):
        prior_spec = dict(spec)
        prior_spec["start"] = spec["prior_start"]
        prior_spec["end"] = spec["prior_end"]
        prior = summarize(select_lines(lines, prior_spec))
    budget_result = budget_view(budget, spec)
    payload = {
        "id": spec["id"],
        "label": spec["label"],
        "source_actual": actual,
        "source_budget": {
            "class": budget_result["class"],
            "expected_cells": budget_result.get("expected_cells"),
            "available_cells": budget_result.get("available_cells"),
            "missing_keys": budget_result.get("missing_keys", []),
            "available_net_revenue": budget_result.get("available_net_revenue"),
            "available_gross_profit": budget_result.get("available_gross_profit"),
            "available_gross_margin": budget_result.get("available_gross_margin"),
        },
        "semantic_model": semantic(actual, budget_result),
        "comparison": comparison(actual, prior),
    }
    if spec.get("bridge") and prior is not None:
        payload["gross_profit_bridge"] = bridge(actual, prior)
    return payload


def supported(
    slice_id: str,
    label: str,
    start: date | None,
    end: date | None,
    months: list[date],
    regions: list[str],
    categories: list[str],
    prior: tuple[date, date] | None = None,
    with_bridge: bool = False,
    **filters: str,
) -> dict[str, object]:
    spec: dict[str, object] = {
        "id": slice_id,
        "label": label,
        "start": start,
        "end": end,
        "grain_supported": True,
        "budget_months": months,
        "regions": regions,
        "categories": categories,
        "bridge": with_bridge,
    }
    spec.update(filters)
    if prior:
        spec["prior_start"], spec["prior_end"] = prior
    return spec


def unsupported(slice_id: str, label: str, start: date | None, end: date | None, **filters: str) -> dict[str, object]:
    return {
        "id": slice_id,
        "label": label,
        "start": start,
        "end": end,
        "grain_supported": False,
        **filters,
    }


def patterns(slices: dict[str, dict[str, object]]) -> list[dict[str, object]]:
    ytd = slices["ytd_2026"]
    prior = slices["ytd_2025"]["source_actual"]
    current = ytd["source_actual"]
    semantic_ytd = ytd["semantic_model"]
    south = slices["south_ytd_2026"]["semantic_model"]
    midwest = slices["midwest_ytd_2026"]["semantic_model"]
    furniture_now = slices["furniture_ytd_2026"]["source_actual"]
    furniture_then = slices["furniture_ytd_2026"]["comparison"]["prior_actual"]
    tech_now = slices["tech_ytd_2026"]["source_actual"]
    tech_then = slices["tech_ytd_2026"]["comparison"]["prior_actual"]
    partner = slices["partner_ytd_2026"]["source_actual"]
    direct = slices["direct_ytd_2026"]["source_actual"]
    checks = [
        ("Net revenue exceeds budget", current["net_revenue"] > semantic_ytd["budget_net_revenue"]),
        ("Net revenue exceeds the prior-year period", current["net_revenue"] > prior["net_revenue"]),
        ("Gross margin is below the budget margin", current["gross_margin"] < semantic_ytd["budget_gross_margin"]),
        (
            "Gross profit growth is slower than revenue growth",
            ytd["comparison"]["gross_profit_change_pct"] < ytd["comparison"]["revenue_change_pct"],
        ),
        ("South exceeds its revenue plan", south["revenue_variance"] > 0),
        ("Midwest is below its revenue plan", midwest["revenue_variance"] < 0),
        (
            "Furniture discount rate is higher than the prior year",
            furniture_now["discount_rate"] > furniture_then["discount_rate"],
        ),
        ("Furniture margin is lower than the prior year", furniture_now["gross_margin"] < furniture_then["gross_margin"]),
        ("Technology unit cost is higher than the prior year", tech_now["unit_cost"] > tech_then["unit_cost"]),
        (
            "Technology revenue growth exceeds profit growth",
            slices["tech_ytd_2026"]["comparison"]["revenue_change_pct"]
            > slices["tech_ytd_2026"]["comparison"]["gross_profit_change_pct"],
        ),
        ("Partner discount rate is higher than Direct", partner["discount_rate"] > direct["discount_rate"]),
        ("Partner margin is lower than Direct", partner["gross_margin"] < direct["gross_margin"]),
    ]
    results = []
    for name, passed in checks:
        if not passed:
            fail(f"Business pattern failed: {name}.")
        results.append({"name": name, "passed": bool(passed)})
    return results


def json_ready(value: object) -> object:
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, dict):
        return {key: json_ready(item) for key, item in value.items()}
    if isinstance(value, list):
        return [json_ready(item) for item in value]
    return value


def money_text(value: object) -> str:
    if value is None:
        return "blank"
    amount = money(value) if isinstance(value, Decimal) else value
    sign = "-" if amount < 0 else ""
    return f"{sign}${abs(amount):,.2f}"


def pct_text(value: object) -> str:
    if value is None:
        return "blank"
    return f"{(value * HUNDRED):,.2f}%"


def pp_text(value: object) -> str:
    if value is None:
        return "blank"
    return f"{value:,.2f} pp"


def write_markdown(payload: dict[str, object], line_count: int, order_count: int) -> None:
    narrative = payload["narrative"]
    ytd = next(item for item in payload["slices"] if item["id"] == "ytd_2026")
    prior = next(item for item in payload["slices"] if item["id"] == "ytd_2025")
    lines = [
        "# Dataset validation results",
        "",
        "Independent CSV validation for Harborline Supply. This file does not test DAX, calculation groups, report visuals, or interactions.",
        "",
        f"Seed `{payload['seed']}`. Generator version `{payload['generator_version']}`. Lines `{line_count}`. Orders `{order_count}`. Budget rows `575`.",
        "",
        "## Hand-worked examples",
        "",
        "A quantity of 1 at $19.99 with a 7.5% discount rounds the discount half up from $1.49925 to $1.50. Net revenue is $18.49. At an $8.00 unit cost, gross profit is $10.49.",
        "",
        "A rate difference of 0.38 minus 0.40 is -0.02. The percentage-point measure is -2.0 and displays as -2.0 pp. The same scaling returns 2.0, 0.0, and blank.",
        "",
        "## January–November 2026",
        "",
        f"- Net revenue {money_text(ytd['source_actual']['net_revenue'])} versus budget {money_text(ytd['semantic_model']['budget_net_revenue'])}. Attainment {pct_text(ytd['semantic_model']['revenue_attainment'])}.",
        f"- Prior-year net revenue {money_text(prior['source_actual']['net_revenue'])}. Revenue growth {pct_text(ytd['comparison']['revenue_change_pct'])}.",
        f"- Gross profit {money_text(ytd['source_actual']['gross_profit'])} versus prior {money_text(prior['source_actual']['gross_profit'])}. Gross profit growth {pct_text(ytd['comparison']['gross_profit_change_pct'])}.",
        f"- Gross margin {pct_text(ytd['source_actual']['gross_margin'])} versus budget margin {pct_text(ytd['semantic_model']['budget_gross_margin'])}. Margin gap {pp_text(ytd['semantic_model']['margin_variance_vs_budget_pp'])}.",
        "",
        "## Pattern results",
        "",
    ]
    for item in narrative:
        status = "Pass" if item["passed"] else "Fail"
        lines.append(f"- {status}: {item['name']}")
    lines.extend(
        [
            "",
            "## Budget coverage",
            "",
            "The full grid is 576 month × category × region cells. The file contains 575. The only missing cell is West × Technology Accessories × January 2024.",
            "",
            "A context that includes that cell is incomplete. Available budget can be identified, and variance and attainment stay blank. January–November 2026 does not include the cell, so its budget comparison is complete. December 2026 budget is complete and is outside that headline window.",
            "",
            "Channel, product, account, and segment filters are unsupported budget grain. Their budget measures stay blank. No zero-valued budget row is present. A stored zero would count as coverage and would make attainment blank when the budget amount is zero.",
            "",
            "## Gross profit bridge",
            "",
            "For January–November 2026 versus the same dates in 2025, prior gross profit plus the gross-sales change, the discount effect, and the cost effect equals current gross profit to the cent.",
            "",
        ]
    )
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    (VALIDATION_DIR / "data-validation-results.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def check_manifest(line_count: int) -> tuple[int, str]:
    manifest = json.loads((SAMPLE_DIR / "generation_manifest.json").read_text(encoding="utf-8"))
    if manifest.get("seed") != 20251215 or "generated_at" in manifest:
        fail("Manifest seed is not 20251215, or it contains a timestamp.")
    data_files = [
        "DimCategory.csv",
        "DimChannel.csv",
        "DimCustomer.csv",
        "DimProduct.csv",
        "DimRegion.csv",
        "FactBudget.csv",
        "FactSales.csv",
    ]
    for name in data_files:
        digest = sha256(SAMPLE_DIR / name)
        if manifest["checksums_sha256"].get(name) != digest:
            fail(f"Checksum mismatch for {name}.")
        if manifest["row_counts"].get(name) != sum(1 for _ in (SAMPLE_DIR / name).open(encoding="utf-8")) - 1:
            fail(f"Manifest row count mismatch for {name}.")
    if manifest["row_counts"].get("FactSales.csv") != line_count:
        fail("Manifest sales count does not match the loaded lines.")
    return int(manifest["seed"]), str(manifest["generator_version"])


def main() -> None:
    hand_worked()
    tables = load()
    checked = validate_integrity(tables)
    lines = checked["lines"]
    budget = checked["budget"]
    names = checked["names"]
    regions = [names["region"][name] for name in ("Northeast", "Midwest", "South", "West")]
    categories = [names["category"][name] for name in ("Facilities Consumables", "Safety Equipment", "Furniture", "Technology Accessories")]
    furniture = names["category"]["Furniture"]
    technology = names["category"]["Technology Accessories"]
    south = names["region"]["South"]
    midwest = names["region"]["Midwest"]
    partner = names["channel"]["Partner"]
    direct = names["channel"]["Direct"]
    launched = checked["launched"][0]
    discontinued = checked["discontinued"]
    specs = [
        supported("unfiltered", "All dates in the model, including December 2026 budget", None, None, all_budget_months(), regions, categories),
        supported("full_year_2025", "Calendar year 2025", date(2025, 1, 1), date(2025, 12, 31), months_in(date(2025, 1, 1), date(2025, 12, 31)), regions, categories, prior=(date(2024, 1, 1), date(2024, 12, 31)), with_bridge=True),
        supported("ytd_2026", "1 Jan 2026 through 30 Nov 2026", *YTD_2026, months_in(*YTD_2026), regions, categories, prior=YTD_2025, with_bridge=True),
        supported("ytd_2025", "1 Jan 2025 through 30 Nov 2025", *YTD_2025, months_in(*YTD_2025), regions, categories),
        supported("march_2026", "March 2026", date(2026, 3, 1), date(2026, 3, 31), [month_start(2026, 3)], regions, categories, prior=(date(2025, 3, 1), date(2025, 3, 31))),
        supported("south_2025", "South, calendar year 2025", date(2025, 1, 1), date(2025, 12, 31), months_in(date(2025, 1, 1), date(2025, 12, 31)), [south], categories),
        supported("furniture_ytd_2026", "Furniture, January–November 2026", *YTD_2026, months_in(*YTD_2026), regions, [furniture], prior=YTD_2025),
        supported("tech_ytd_2026", "Technology Accessories, January–November 2026", *YTD_2026, months_in(*YTD_2026), regions, [technology], prior=YTD_2025),
        supported("south_ytd_2026", "South, January–November 2026", *YTD_2026, months_in(*YTD_2026), [south], categories),
        supported("midwest_ytd_2026", "Midwest, January–November 2026", *YTD_2026, months_in(*YTD_2026), [midwest], categories),
        supported("year_2024", "Calendar year 2024, includes the missing budget cell", date(2024, 1, 1), date(2024, 12, 31), months_in(date(2024, 1, 1), date(2024, 12, 31)), regions, categories),
        supported("west_all", "West, all budget months", None, None, all_budget_months(), [names["region"]["West"]], categories),
        supported("tech_all", "Technology Accessories, all budget months", None, None, all_budget_months(), regions, [technology]),
        supported("west_tech_all_months", "West x Technology Accessories, all months", None, None, all_budget_months(), [names["region"]["West"]], [technology]),
        supported("january_2024", "January 2024, all categories and regions", date(2024, 1, 1), date(2024, 1, 31), [month_start(2024, 1)], regions, categories),
        supported("missing_budget_cell", "West x Technology Accessories x January 2024", date(2024, 1, 1), date(2024, 1, 31), [month_start(2024, 1)], [names["region"]["West"]], [technology]),
        supported("december_2026", "December 2026", date(2026, 12, 1), date(2026, 12, 31), [month_start(2026, 12)], regions, categories, prior=(date(2025, 12, 1), date(2025, 12, 31))),
        unsupported("partner_ytd_2026", "Partner, January–November 2026", *YTD_2026, channel=partner),
        unsupported("direct_ytd_2026", "Direct, January–November 2026", *YTD_2026, channel=direct),
        unsupported("sku_prd_01", "PRD-01, all actual dates", None, None, product=checked["full_history_product"]),
        unsupported("customer_acct_001", "ACCT-001, all actual dates", None, None, customer="ACCT-001"),
        unsupported("public_sector", "Public Sector, all actual dates", None, None, segment="Public Sector"),
        unsupported("new_product", f"{launched}, all actual dates", None, None, product=launched, prior_start=date(2025, 1, 1), prior_end=date(2025, 12, 31)),
        unsupported("new_product_2025", f"{launched} in 2025", date(2025, 1, 1), date(2025, 12, 31), product=launched),
        unsupported("discontinued_2026", f"{discontinued} in 2026", *YTD_2026, product=discontinued, prior_start=YTD_2025[0], prior_end=YTD_2025[1]),
    ]
    built = [build_slice(lines, budget, spec) for spec in specs]
    slice_index = {item["id"]: item for item in built}
    narrative = patterns(slice_index)
    seed, version = check_manifest(len(lines))
    payload = {
        "schema_version": "1.0.0",
        "source": "validate_expected_values.py read the sample-data CSVs. It did not import generate_sales.py.",
        "seed": seed,
        "generator_version": version,
        "as_of_date": AS_OF.isoformat(),
        "status": "dataset validation only; DAX and report behavior are not executed here",
        "tolerances": {
            "money": "0.01",
            "counts": "exact",
            "ratios": "0.0001 absolute",
            "percentage_points": "0.01 absolute on the scaled measure value",
        },
        "contracts": {
            "blank": None,
            "revenue_means": "net revenue",
            "percentage_point_measure": "Ratio difference times 100. A raw difference of -0.02 is measure value -2.0 and displays as -2.0 pp. It is not a percent format.",
            "budget_classes": {
                "complete": "Every month x category x region cell in the filter exists. Variance and attainment are actual minus budget.",
                "incomplete_coverage": "At least one expected cell is missing. available_budget identifies the stored amount. budget_net_revenue, variance, and attainment are null.",
                "unsupported_grain": "Product, account, segment, channel, or a partial month. Budget amounts, completeness, variance, and attainment are null. Do not allocate.",
                "zero_budget": "A stored zero would be present coverage. This dataset has no zero budget. Attainment on a zero budget is null.",
                "no_actuals": "Actual measures are null, not zero. Variance and attainment are null even when budget coverage is complete.",
            },
            "as_of_date": "2026-11-30. The default headline uses actuals, budget, and prior-year actuals through that month-day. December 2026 budget stays on the monthly trend only.",
            "order_count": "Distinct OrderId inside the requested period. Do not sum order counts across months or categories.",
            "calculation_group": "Prior-year and year-to-date items recalculate in that period or return null. They must not repeat the current value under a comparison label.",
        },
        "percentage_point_examples": [
            {"name": "positive", "raw_difference": "0.02", "measure_value": "2.0", "display": "2.0 pp"},
            {"name": "negative", "raw_difference": "-0.02", "measure_value": "-2.0", "display": "-2.0 pp"},
            {"name": "zero", "raw_difference": "0", "measure_value": "0.0", "display": "0.0 pp"},
            {"name": "blank", "raw_difference": None, "measure_value": None, "display": None},
        ],
        "narrative": narrative,
        "slices": built,
    }
    headline = slice_index["ytd_2026"]
    print(
        "ytd_net",
        headline["source_actual"]["net_revenue"],
        "budget",
        headline["semantic_model"]["budget_net_revenue"],
        "prior",
        slice_index["ytd_2025"]["source_actual"]["net_revenue"],
        "margin",
        headline["source_actual"]["gross_margin"],
        "budget_margin",
        headline["semantic_model"]["budget_gross_margin"],
    )
    if FAILURES:
        print(f"FAILED {len(FAILURES)} checks")
        for message in FAILURES:
            print(f"- {message}")
        raise SystemExit(1)
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    (VALIDATION_DIR / "expected_values.json").write_text(
        json.dumps(json_ready(payload), indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    write_markdown(payload, len(lines), checked["orders"])
    print(f"passed lines={len(lines)} orders={checked['orders']} slices={len(built)}")


if __name__ == "__main__":
    main()
