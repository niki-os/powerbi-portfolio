#!/usr/bin/env python3
"""Independent expected values for the synthetic trading journal.

This script does not import the generator. It reads the CSV tables, recomputes
P&L from prices, direction, quantity, and the instrument multipliers, and
writes the portfolio statistics the future DAX measures must match.

Worked examples at the top are hand-calculated. They lock the formula before
any generated row is trusted.

    python3 projects/trading-intelligence/data/validate_expected_values.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from datetime import date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DIR = PROJECT_DIR / "sample-data"
VALIDATION_DIR = PROJECT_DIR / "validation"

TICK = Decimal("0.25")
MONEY = Decimal("0.01")
R_QUANT = Decimal("0.0001")
PLANNED_RISK = Decimal("500.00")
RISK_LOW = Decimal("200.00")
RISK_HIGH = Decimal("750.00")
REFERENCE_EQUITY = Decimal("100000.00")
SEED = 20251207
VERSION = "1.0.0"
TIMEZONE = "America/New_York"
DISCLAIMER = (
    "Synthetic demonstration data. Not a brokerage statement, not a real trading "
    "record, and not investment advice. Prices are a seeded random walk, not "
    "historical market data."
)

# Public CME equity-index contract specs. Commissions are the dataset's
# synthetic round-turn assumption, not an exchange fee schedule.
PUBLIC_SPECS = {
    "ES": {
        "name": "E-mini S&P 500",
        "underlying": "S&P 500",
        "product_size": "E-mini",
        "path": "ES",
        "point": Decimal("50.00"),
        "tick_value": Decimal("12.50"),
        "commission": Decimal("4.50"),
    },
    "MES": {
        "name": "Micro E-mini S&P 500",
        "underlying": "S&P 500",
        "product_size": "Micro E-mini",
        "path": "ES",
        "point": Decimal("5.00"),
        "tick_value": Decimal("1.25"),
        "commission": Decimal("1.24"),
    },
    "NQ": {
        "name": "E-mini Nasdaq-100",
        "underlying": "Nasdaq-100",
        "product_size": "E-mini",
        "path": "NQ",
        "point": Decimal("20.00"),
        "tick_value": Decimal("5.00"),
        "commission": Decimal("4.50"),
    },
    "MNQ": {
        "name": "Micro E-mini Nasdaq-100",
        "underlying": "Nasdaq-100",
        "product_size": "Micro E-mini",
        "path": "NQ",
        "point": Decimal("2.00"),
        "tick_value": Decimal("0.50"),
        "commission": Decimal("1.24"),
    },
}

HOLIDAYS = {
    date(2025, 1, 1): "New Year's Day",
    date(2025, 1, 20): "Martin Luther King Jr. Day",
    date(2025, 2, 17): "Presidents Day",
    date(2025, 4, 18): "Good Friday",
    date(2025, 5, 26): "Memorial Day",
    date(2025, 6, 19): "Juneteenth",
    date(2025, 7, 4): "Independence Day",
    date(2025, 9, 1): "Labor Day",
    date(2025, 11, 27): "Thanksgiving Day",
    date(2025, 12, 25): "Christmas Day",
}
TIME_OFF_START = date(2025, 7, 14)
TIME_OFF_END = date(2025, 7, 18)
MONTH_NAMES = (
    "",
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)
DAY_NAMES = ("", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MONTH_CODE = {3: "H", 6: "M", 9: "U", 12: "Z"}

FACT_COLUMNS = [
    "TradeId",
    "TradeCode",
    "DataClassification",
    "InstrumentKey",
    "StrategyKey",
    "SessionKey",
    "ContractCode",
    "EntryDateKey",
    "ExitDateKey",
    "EntryTimestamp",
    "ExitTimestamp",
    "EntryHour",
    "EntryMinute",
    "HoldMinutes",
    "Direction",
    "DirectionSign",
    "Quantity",
    "EntryPrice",
    "ExitPrice",
    "StopPrice",
    "GrossPnL",
    "Commission",
    "NetPnL",
    "InitialRisk",
    "PlannedRisk",
    "RMultiple",
    "Outcome",
    "RuleAdherence",
    "RuleBreakReason",
    "ExitReason",
]
SESSION_ORDER = [
    "Asia Overnight",
    "London",
    "Pre-Market",
    "RTH Open",
    "RTH Midday",
    "RTH Afternoon",
    "After Hours",
]
SESSION_CLOSE = {
    "London": time(8, 0),
    "Pre-Market": time(9, 30),
    "RTH Open": time(11, 0),
    "RTH Midday": time(14, 0),
    "RTH Afternoon": time(16, 0),
    "After Hours": time(17, 0),
}
STRATEGY_ORDER = [
    "Opening Drive",
    "VWAP Reversion",
    "Trend Continuation",
    "Opening Range Breakout",
    "Afternoon Continuation",
]
REASON_ORDER = [
    "None",
    "Oversized",
    "Stop not honored",
    "No valid setup",
    "Revenge entry",
]
EXIT_ORDER = ["Target", "Stop", "Early scratch", "Time stop", "Stop exceeded"]


def money(amount: Decimal) -> Decimal:
    quantized = amount.quantize(MONEY, rounding=ROUND_HALF_UP)
    if quantized == 0:
        return Decimal("0.00")
    return quantized


def quant_r(amount: Decimal) -> Decimal:
    quantized = amount.quantize(R_QUANT, rounding=ROUND_HALF_UP)
    if quantized == 0:
        return Decimal("0.0000")
    return quantized


def economics(
    entry: Decimal,
    exit_price: Decimal,
    stop: Decimal,
    direction: str,
    quantity: int,
    point_value: Decimal,
    commission_rate: Decimal,
) -> tuple[Decimal, Decimal, Decimal, Decimal, Decimal, str]:
    """Recompute closed-trade results from inputs. Direction text sets the sign."""
    sign = 1 if direction == "Long" else -1
    qty = Decimal(quantity)
    gross = money(sign * (exit_price - entry) * point_value * qty)
    commission = money(commission_rate * qty)
    net = money(gross - commission)
    initial_risk = money(abs(entry - stop) * point_value * qty)
    if initial_risk <= 0:
        raise ValueError("Initial risk must be positive.")
    r_multiple = quant_r(net / initial_risk)
    if net > 0:
        outcome = "Win"
    elif net < 0:
        outcome = "Loss"
    else:
        outcome = "Breakeven"
    return gross, commission, net, initial_risk, r_multiple, outcome


def worked_examples() -> list[dict[str, str]]:
    """Hand-calculated cases. These do not use the generated journal."""
    cases = []

    def run(name: str, **kwargs) -> None:
        gross, commission, net, risk, r_multiple, outcome = economics(
            kwargs["entry"],
            kwargs["exit"],
            kwargs["stop"],
            kwargs["direction"],
            kwargs["quantity"],
            kwargs["point"],
            kwargs["commission_rate"],
        )
        expected = kwargs["expected"]
        actual = {
            "gross": gross,
            "commission": commission,
            "net": net,
            "risk": risk,
            "r": r_multiple,
            "outcome": outcome,
        }
        problems = [key for key, value in expected.items() if actual[key] != value]
        cases.append(
            {
                "name": name,
                "passed": not problems,
                "detail": "passed" if not problems else f"mismatch on {', '.join(problems)}: {actual}",
                "gross": format(gross, "f"),
                "commission": format(commission, "f"),
                "net": format(net, "f"),
                "initial_risk": format(risk, "f"),
                "r_multiple": format(r_multiple, "f"),
                "outcome": outcome,
            }
        )

    run(
        "Long ES, 2-point winner, 8-point stop, 1 contract",
        direction="Long",
        quantity=1,
        entry=Decimal("6000.00"),
        exit=Decimal("6002.00"),
        stop=Decimal("5992.00"),
        point=Decimal("50"),
        commission_rate=Decimal("4.50"),
        expected={
            "gross": Decimal("100.00"),
            "commission": Decimal("4.50"),
            "net": Decimal("95.50"),
            "risk": Decimal("400.00"),
            "r": Decimal("0.2388"),
            "outcome": "Win",
        },
    )
    run(
        "Short MNQ, 10-point loss, 40-point stop, 5 contracts",
        direction="Short",
        quantity=5,
        entry=Decimal("21000.00"),
        exit=Decimal("21010.00"),
        stop=Decimal("21040.00"),
        point=Decimal("2"),
        commission_rate=Decimal("1.24"),
        expected={
            "gross": Decimal("-100.00"),
            "commission": Decimal("6.20"),
            "net": Decimal("-106.20"),
            "risk": Decimal("400.00"),
            "r": Decimal("-0.2655"),
            "outcome": "Loss",
        },
    )
    run(
        "Long MES, 5 ticks, tick value matches point value",
        direction="Long",
        quantity=10,
        entry=Decimal("6000.00"),
        exit=Decimal("6001.25"),
        stop=Decimal("5996.00"),
        point=Decimal("5"),
        commission_rate=Decimal("1.24"),
        expected={
            "gross": Decimal("62.50"),
            "commission": Decimal("12.40"),
            "net": Decimal("50.10"),
            "risk": Decimal("200.00"),
            "r": Decimal("0.2505"),
            "outcome": "Win",
        },
    )
    # 5 ticks * $1.25 * 10 contracts is the same $62.50 as 1.25 points * $5 * 10.
    tick_gross = money(Decimal(5) * Decimal("1.25") * Decimal(10))
    if tick_gross != Decimal("62.50"):
        cases.append(
            {
                "name": "MES tick-value identity",
                "passed": False,
                "detail": f"tick gross was {tick_gross}",
                "gross": format(tick_gross, "f"),
                "commission": "",
                "net": "",
                "initial_risk": "",
                "r_multiple": "",
                "outcome": "",
            }
        )
    else:
        cases.append(
            {
                "name": "MES tick-value identity (5 ticks x $1.25 x 10)",
                "passed": True,
                "detail": "passed",
                "gross": "62.50",
                "commission": "",
                "net": "",
                "initial_risk": "",
                "r_multiple": "",
                "outcome": "",
            }
        )
    run(
        "Short NQ, 20-point winner, 25-point stop, 1 contract",
        direction="Short",
        quantity=1,
        entry=Decimal("21000.00"),
        exit=Decimal("20980.00"),
        stop=Decimal("21025.00"),
        point=Decimal("20"),
        commission_rate=Decimal("4.50"),
        expected={
            "gross": Decimal("400.00"),
            "commission": Decimal("4.50"),
            "net": Decimal("395.50"),
            "risk": Decimal("500.00"),
            "r": Decimal("0.7910"),
            "outcome": "Win",
        },
    )
    return cases


def third_friday(year: int, month: int) -> date:
    first = date(year, month, 1)
    offset = (4 - first.weekday()) % 7
    return first + timedelta(days=offset + 14)


def contract_code(symbol: str, entry_day: date) -> str:
    candidates = []
    for year in (entry_day.year, entry_day.year + 1):
        for month in (3, 6, 9, 12):
            roll = third_friday(year, month) - timedelta(days=8)
            candidates.append((roll, year, month))
    _, year, month = min(item for item in candidates if entry_day < item[0])
    return f"{symbol}{MONTH_CODE[month]}{year % 100:02d}"


def assert_contract_calendar() -> None:
    assert third_friday(2025, 3) == date(2025, 3, 21)
    assert third_friday(2025, 6) == date(2025, 6, 20)
    assert third_friday(2025, 9) == date(2025, 9, 19)
    assert third_friday(2025, 12) == date(2025, 12, 19)
    assert contract_code("ES", date(2025, 1, 2)) == "ESH25"
    assert contract_code("MES", date(2025, 3, 12)) == "MESH25"
    assert contract_code("NQ", date(2025, 3, 13)) == "NQM25"
    assert contract_code("MNQ", date(2025, 6, 11)) == "MNQM25"
    assert contract_code("ES", date(2025, 6, 12)) == "ESU25"
    assert contract_code("NQ", date(2025, 9, 10)) == "NQU25"
    assert contract_code("ES", date(2025, 9, 11)) == "ESZ25"
    assert contract_code("MES", date(2025, 12, 10)) == "MESZ25"
    assert contract_code("MNQ", date(2025, 12, 11)) == "MNQH26"


def is_cash_session_day(day: date) -> bool:
    return day.weekday() < 5 and day not in HOLIDAYS


def is_futures_trading_day(day: date) -> bool:
    if day.weekday() == 5 or day in HOLIDAYS:
        return False
    if day.weekday() == 6:
        return (day + timedelta(days=1)) not in HOLIDAYS
    return True


def sessions_open(day: date) -> set[str]:
    if day.weekday() == 5 or day in HOLIDAYS:
        return set()
    if day.weekday() == 6:
        if (day + timedelta(days=1)) in HOLIDAYS:
            return set()
        return {"Asia Overnight"}
    names = {"London", "Pre-Market", "RTH Open", "RTH Midday", "RTH Afternoon", "After Hours"}
    if day.weekday() <= 3 and (day + timedelta(days=1)) not in HOLIDAYS:
        names.add("Asia Overnight")
    return names


def session_for_entry(stamp: datetime) -> str:
    clock = stamp.time()
    if clock >= time(18, 0):
        return "Asia Overnight"
    if time(2, 0) <= clock < time(8, 0):
        return "London"
    if time(8, 0) <= clock < time(9, 30):
        return "Pre-Market"
    if time(9, 30) <= clock < time(11, 0):
        return "RTH Open"
    if time(11, 0) <= clock < time(14, 0):
        return "RTH Midday"
    if time(14, 0) <= clock < time(16, 0):
        return "RTH Afternoon"
    if time(16, 0) <= clock < time(17, 0):
        return "After Hours"
    raise ValueError(f"No session for {stamp}.")


def session_deadline(session_name: str, entry_ts: datetime) -> datetime:
    if session_name == "Asia Overnight":
        return datetime.combine(entry_ts.date() + timedelta(days=1), time(2, 0))
    return datetime.combine(entry_ts.date(), SESSION_CLOSE[session_name])


def price_ticks(amount: Decimal) -> int:
    quotient = amount / TICK
    integral = quotient.to_integral_value(rounding=ROUND_HALF_UP)
    if quotient != integral:
        raise ValueError(f"{amount} is not on a 0.25 tick")
    return int(integral)


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        return list(reader.fieldnames or []), rows


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def parse_bool(value: str) -> bool:
    if value == "true":
        return True
    if value == "false":
        return False
    raise ValueError(value)


def check(checks: list[dict], name: str, category: str, passed: bool, detail: str) -> None:
    checks.append(
        {
            "name": name,
            "category": category,
            "status": "pass" if passed else "fail",
            "detail": detail,
        }
    )


def fmt_money_text(amount: Decimal) -> str:
    quantized = money(amount)
    sign = "-" if quantized < 0 else ""
    return f"{sign}${abs(quantized):,.2f}"


def fmt_num(amount: Decimal | None, places: str) -> str:
    if amount is None:
        return "n/a"
    quantized = amount.quantize(Decimal(places), rounding=ROUND_HALF_UP)
    return format(quantized, "f")


def fmt_pct(numerator: Decimal, denominator: Decimal) -> str:
    if denominator == 0:
        return "n/a"
    value = (numerator / denominator * Decimal(100)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return f"{format(value, 'f')}%"


def portfolio_metrics(trades: list[dict]) -> dict:
    count = len(trades)
    gross = sum((trade["gross"] for trade in trades), Decimal("0"))
    commission = sum((trade["commission"] for trade in trades), Decimal("0"))
    net = sum((trade["net"] for trade in trades), Decimal("0"))
    risk = sum((trade["initial_risk"] for trade in trades), Decimal("0"))
    r_sum = sum((trade["r"] for trade in trades), Decimal("0"))
    hold = sum((trade["hold"] for trade in trades), 0)
    wins = [trade for trade in trades if trade["outcome"] == "Win"]
    losses = [trade for trade in trades if trade["outcome"] == "Loss"]
    breakevens = [trade for trade in trades if trade["outcome"] == "Breakeven"]
    win_sum = sum((trade["net"] for trade in wins), Decimal("0"))
    loss_sum = sum((trade["net"] for trade in losses), Decimal("0"))
    count_d = Decimal(count)
    decided = Decimal(len(wins) + len(losses))
    avg_win = (win_sum / Decimal(len(wins))) if wins else None
    avg_loss = (loss_sum / Decimal(len(losses))) if losses else None
    payoff = (avg_win / abs(avg_loss)) if avg_win is not None and avg_loss not in (None, 0) else None
    expectancy = net / count_d
    component = Decimal("0")
    if wins:
        component += (Decimal(len(wins)) / count_d) * (win_sum / Decimal(len(wins)))
    if losses:
        component += (Decimal(len(losses)) / count_d) * (loss_sum / Decimal(len(losses)))
    profit_factor = (win_sum / abs(loss_sum)) if loss_sum < 0 else None
    adherent = [trade for trade in trades if trade["adherence"] == "Adherent"]
    broken = [trade for trade in trades if trade["adherence"] == "Broken"]
    nets = sorted(trade["net"] for trade in trades)
    if count % 2 == 1:
        median_net = nets[count // 2]
    else:
        median_net = money((nets[count // 2 - 1] + nets[count // 2]) / 2)
    r_values = sorted(trade["r"] for trade in trades)
    if count % 2 == 1:
        median_r = r_values[count // 2]
    else:
        median_r = quant_r((r_values[count // 2 - 1] + r_values[count // 2]) / 2)
    mean_net = expectancy
    variance = sum((trade["net"] - mean_net) ** 2 for trade in trades) / count_d
    stdev = variance.sqrt()
    return {
        "trade_count": count,
        "gross": money(gross),
        "commission": money(commission),
        "net": money(net),
        "initial_risk": money(risk),
        "win_count": len(wins),
        "loss_count": len(losses),
        "breakeven_count": len(breakevens),
        "win_rate": (Decimal(len(wins)) / decided) if decided else None,
        "average_win": money(avg_win) if avg_win is not None else None,
        "average_loss": money(avg_loss) if avg_loss is not None else None,
        "payoff_ratio": payoff,
        "expectancy": money(expectancy),
        "expectancy_from_components": money(component),
        "profit_factor": profit_factor,
        "average_r": quant_r(r_sum / count_d),
        "realized_r": quant_r(net / risk) if risk else None,
        "average_initial_risk": money(risk / count_d),
        "average_hold_minutes": (Decimal(hold) / count_d),
        "adherent_count": len(adherent),
        "broken_count": len(broken),
        "adherence_rate": Decimal(len(adherent)) / count_d,
        "net_adherent": money(sum((trade["net"] for trade in adherent), Decimal("0"))),
        "net_broken": money(sum((trade["net"] for trade in broken), Decimal("0"))),
        "expectancy_adherent": money(sum((trade["net"] for trade in adherent), Decimal("0")) / Decimal(len(adherent)))
        if adherent
        else None,
        "expectancy_broken": money(sum((trade["net"] for trade in broken), Decimal("0")) / Decimal(len(broken)))
        if broken
        else None,
        "average_r_adherent": quant_r(sum((trade["r"] for trade in adherent), Decimal("0")) / Decimal(len(adherent)))
        if adherent
        else None,
        "average_r_broken": quant_r(sum((trade["r"] for trade in broken), Decimal("0")) / Decimal(len(broken)))
        if broken
        else None,
        "median_net": median_net,
        "median_r": median_r,
        "stdev_net": money(stdev),
        "winning_net": money(win_sum),
        "losing_net": money(loss_sum),
    }


def drawdown(trades: list[dict]) -> dict:
    ordered = sorted(trades, key=lambda trade: (trade["exit_ts"], trade["trade_id"]))
    cumulative = Decimal("0")
    peak = Decimal("0")
    peak_code = None
    peak_ts = None
    running_code = None
    running_ts = None
    max_dd = Decimal("0")
    trough_code = None
    trough_ts = None
    trough_cum = Decimal("0")
    peak_at_dd = Decimal("0")
    equity = REFERENCE_EQUITY
    equity_peak = REFERENCE_EQUITY
    max_pct = Decimal("0")
    max_equity_dd = Decimal("0")
    for trade in ordered:
        cumulative = money(cumulative + trade["net"])
        equity = money(REFERENCE_EQUITY + cumulative)
        if cumulative >= peak:
            peak = cumulative
            running_code = trade["trade_code"]
            running_ts = trade["exit_ts"]
        decline = money(peak - cumulative)
        if decline > max_dd:
            max_dd = decline
            trough_code = trade["trade_code"]
            trough_ts = trade["exit_ts"]
            trough_cum = cumulative
            peak_at_dd = peak
            peak_code = running_code
            peak_ts = running_ts
        if equity >= equity_peak:
            equity_peak = equity
        equity_dd = money(equity_peak - equity)
        if equity_peak > 0:
            pct = equity_dd / equity_peak
            if pct > max_pct:
                max_pct = pct
                max_equity_dd = equity_dd
    if peak_code is None and max_dd == 0:
        peak_label = "Start of sample"
    else:
        peak_label = peak_code or "Start of sample"
    return {
        "dollars": max_dd,
        "equity_dollars": max_equity_dd,
        "percent_of_equity_peak": max_pct,
        "peak_trade_code": peak_label,
        "peak_timestamp": peak_ts.strftime("%Y-%m-%d %H:%M:%S") if peak_ts else None,
        "peak_cumulative_net": peak_at_dd,
        "trough_trade_code": trough_code,
        "trough_timestamp": trough_ts.strftime("%Y-%m-%d %H:%M:%S") if trough_ts else None,
        "trough_cumulative_net": trough_cum,
        "ending_equity": money(REFERENCE_EQUITY + sum((trade["net"] for trade in trades), Decimal("0"))),
    }


def longest_streak(trades: list[dict], outcome: str) -> dict:
    ordered = sorted(trades, key=lambda trade: (trade["exit_ts"], trade["trade_id"]))
    best = 0
    best_codes: list[str] = []
    current = 0
    current_codes: list[str] = []
    for trade in ordered:
        if trade["outcome"] == outcome:
            current += 1
            current_codes.append(trade["trade_code"])
            if current > best:
                best = current
                best_codes = list(current_codes)
        else:
            current = 0
            current_codes = []
    return {
        "length": best,
        "start_trade_code": best_codes[0] if best_codes else None,
        "end_trade_code": best_codes[-1] if best_codes else None,
    }


def slice_rows(trades: list[dict], key_fn, order: list | None = None) -> list[dict]:
    groups: dict[str, list[dict]] = {}
    for trade in trades:
        groups.setdefault(str(key_fn(trade)), []).append(trade)
    if order is None:
        keys = sorted(groups)
    else:
        keys = [key for key in order if key in groups] + [key for key in groups if key not in order]
    rows = []
    for key in keys:
        stats = portfolio_metrics(groups[key])
        rows.append({"slice": key, **stats})
    return rows


def md_table(headers: list[str], rows: list[list[str]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def display_slice(stats: dict) -> list[str]:
    return [
        stats["slice"],
        str(stats["trade_count"]),
        fmt_money_text(stats["net"]),
        fmt_pct(Decimal(stats["win_count"]), Decimal(stats["win_count"] + stats["loss_count"])),
        fmt_money_text(stats["expectancy"]),
        fmt_num(stats["profit_factor"], "0.001"),
        format(stats["average_r"], "f"),
        fmt_money_text(stats["average_initial_risk"]),
        fmt_pct(Decimal(stats["adherent_count"]), Decimal(stats["trade_count"])),
    ]


def json_ready(value):
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, dict):
        return {key: json_ready(item) for key, item in value.items()}
    if isinstance(value, list):
        return [json_ready(item) for item in value]
    return value


def build_report(
    checks: list[dict],
    examples: list[dict],
    metrics: dict,
    curve: dict,
    win_streak: dict,
    loss_streak: dict,
    sections: list[tuple[str, list[dict]]],
    hashes: dict[str, str],
) -> str:
    failed = [item for item in checks if item["status"] == "fail"]
    status = "All checks passed." if not failed else f"{len(failed)} check(s) failed."
    headline = [
        "# Validation results",
        "",
        "Synthetic demonstration data. These figures were recomputed from entry price, exit price, stop price, direction, quantity, and `DimInstrument` point values and commission rates. Stored P&L columns were checked, then ignored as inputs.",
        "",
        "The population is the full, unfiltered journal. Future DAX totals with no slicer applied should match this file. Slicer totals should match the slice with the same members.",
        "",
        f"**Status:** {status}",
        "",
        "## Portfolio expected values",
        "",
        md_table(
            ["Metric", "Value"],
            [
                ["Trades", str(metrics["trade_count"])],
                ["Wins / losses / breakeven", f"{metrics['win_count']} / {metrics['loss_count']} / {metrics['breakeven_count']}"],
                ["Total gross P&L", fmt_money_text(metrics["gross"])],
                ["Total commission", fmt_money_text(metrics["commission"])],
                ["Total net P&L", fmt_money_text(metrics["net"])],
                ["Win rate", fmt_pct(Decimal(metrics["win_count"]), Decimal(metrics["win_count"] + metrics["loss_count"]))],
                ["Average win", fmt_money_text(metrics["average_win"])],
                ["Average loss", fmt_money_text(metrics["average_loss"])],
                ["Payoff ratio", fmt_num(metrics["payoff_ratio"], "0.001")],
                ["Expectancy", fmt_money_text(metrics["expectancy"])],
                ["Profit factor", fmt_num(metrics["profit_factor"], "0.001")],
                ["Average R", format(metrics["average_r"], "f")],
                ["Realized R (net / initial risk)", format(metrics["realized_r"], "f")],
                ["Median net P&L", fmt_money_text(metrics["median_net"])],
                ["Median R", format(metrics["median_r"], "f")],
                ["Population standard deviation of trade net P&L", fmt_money_text(metrics["stdev_net"])],
                ["Average initial risk", fmt_money_text(metrics["average_initial_risk"])],
                ["Average hold (minutes)", fmt_num(metrics["average_hold_minutes"], "0.1")],
                ["Rule adherence", fmt_pct(Decimal(metrics["adherent_count"]), Decimal(metrics["trade_count"]))],
                ["Net P&L, adherent trades", fmt_money_text(metrics["net_adherent"])],
                ["Net P&L, broken trades", fmt_money_text(metrics["net_broken"])],
                ["Expectancy, adherent", fmt_money_text(metrics["expectancy_adherent"])],
                ["Expectancy, broken", fmt_money_text(metrics["expectancy_broken"])],
                ["Average R, adherent", format(metrics["average_r_adherent"], "f")],
                ["Average R, broken", format(metrics["average_r_broken"], "f")],
                ["Max drawdown", fmt_money_text(curve["dollars"])],
                ["Max drawdown as % of reference-equity peak", fmt_pct(curve["percent_of_equity_peak"], Decimal(1))],
                ["Ending reference equity", fmt_money_text(curve["ending_equity"])],
                ["Simple return on $100,000 reference equity", fmt_pct(metrics["net"], REFERENCE_EQUITY)],
                ["Longest winning streak", str(win_streak["length"])],
                ["Longest losing streak", str(loss_streak["length"])],
            ],
        ),
        "",
        "Definitions: win rate uses wins divided by wins plus losses and excludes breakeven trades. Average loss is a negative number. Profit factor is the sum of positive net P&L divided by the absolute sum of negative net P&L. Average R weights each trade equally. Realized R divides total net P&L by total initial risk. Simple return divides total net P&L by the $100,000 reference equity and is not a time-weighted return.",
        "",
        "## Drawdown and streaks",
        "",
        f"Trade-level drawdown is the largest peak-to-trough decline in cumulative net P&L, ordered by exit timestamp and then TradeId. Dollar drawdown from a zero base is {fmt_money_text(curve['dollars'])}. The same decline on a curve that starts at $100,000 is {fmt_money_text(curve['equity_dollars'])}.",
        "",
        f"Peak label: {curve['peak_trade_code']}"
        + (f" at {curve['peak_timestamp']}" if curve["peak_timestamp"] else " (the curve's high at the start of the decline)")
        + f". Cumulative net at that peak: {fmt_money_text(curve['peak_cumulative_net'])}.",
        "",
        f"Trough: {curve['trough_trade_code']} at {curve['trough_timestamp']}. Cumulative net at the trough: {fmt_money_text(curve['trough_cumulative_net'])}.",
        "",
        f"Longest winning streak: {win_streak['length']} trades, {win_streak['start_trade_code']} through {win_streak['end_trade_code']}, in exit order. A loss or breakeven resets the streak.",
        "",
        f"Longest losing streak: {loss_streak['length']} trades, {loss_streak['start_trade_code']} through {loss_streak['end_trade_code']}, in exit order.",
        "",
        "## Worked examples",
        "",
        "These cases are calculated by hand in this script. They do not come from the generated journal. One case also checks that ticks times tick value equals points times point value.",
        "",
        md_table(
            ["Example", "Status", "Net", "Initial risk", "R", "Outcome"],
            [
                [
                    item["name"],
                    "pass" if item["passed"] else "fail",
                    item["net"],
                    item["initial_risk"],
                    item["r_multiple"],
                    item["outcome"],
                ]
                for item in examples
            ],
        ),
        "",
        "## Cross-checks",
        "",
        f"Expectancy from the average is {fmt_money_text(metrics['expectancy'])}. The win-rate form is {fmt_money_text(metrics['expectancy_from_components'])}.",
        "",
        f"Winning net {fmt_money_text(metrics['winning_net'])} plus losing net {fmt_money_text(metrics['losing_net'])} equals total net {fmt_money_text(metrics['net'])}.",
        "",
        "## Slices",
        "",
        "Win rate, profit factor, expectancy, and average R use the same definitions as the portfolio section. Adherence is the share of trades in the slice marked Adherent.",
        "",
    ]
    for title, rows in sections:
        headline.extend(
            [
                f"### {title}",
                "",
                md_table(
                    ["Slice", "Trades", "Net P&L", "Win rate", "Expectancy", "Profit factor", "Average R", "Avg initial risk", "Adherence"],
                    [display_slice(row) for row in rows],
                ),
                "",
            ]
        )
    headline.extend(
        [
            "## Data-quality checks",
            "",
            md_table(
                ["Category", "Check", "Status", "Detail"],
                [[item["category"], item["name"], item["status"], item["detail"].replace("|", "/")] for item in checks],
            ),
            "",
            "## File fingerprints",
            "",
            "SHA-256 of the files this run read. A regenerated sample with the same seed should reproduce these hashes on CPython.",
            "",
            md_table(["File", "SHA-256"], [[name, digest] for name, digest in hashes.items()]),
            "",
        ]
    )
    return "\n".join(headline)


def main() -> int:
    assert_contract_calendar()
    examples = worked_examples()
    checks: list[dict] = []
    for example in examples:
        check(checks, f"Worked example: {example['name']}", "formula", example["passed"], example["detail"])

    required = {
        "FactTrades.csv": FACT_COLUMNS,
        "DimDate.csv": None,
        "DimInstrument.csv": None,
        "DimStrategy.csv": None,
        "DimSession.csv": None,
        "ModelParameters.csv": None,
        "generation_manifest.json": None,
    }
    missing = [name for name in required if not (SAMPLE_DIR / name).exists()]
    path_file = VALIDATION_DIR / "underlying_reference_path.json"
    if not path_file.exists():
        missing.append("validation/underlying_reference_path.json")
    if missing:
        print("Missing files: " + ", ".join(missing), file=sys.stderr)
        return 1

    fact_columns, fact_raw = read_csv(SAMPLE_DIR / "FactTrades.csv")
    _, date_rows = read_csv(SAMPLE_DIR / "DimDate.csv")
    _, instrument_rows = read_csv(SAMPLE_DIR / "DimInstrument.csv")
    _, strategy_rows = read_csv(SAMPLE_DIR / "DimStrategy.csv")
    _, session_rows = read_csv(SAMPLE_DIR / "DimSession.csv")
    _, parameter_rows = read_csv(SAMPLE_DIR / "ModelParameters.csv")
    manifest = json.loads((SAMPLE_DIR / "generation_manifest.json").read_text(encoding="utf-8"))
    path_payload = json.loads(path_file.read_text(encoding="utf-8"))

    check(checks, "Fact column order", "schema", fact_columns == FACT_COLUMNS, "FactTrades headers match the data dictionary.")
    parameter_detail = "One parameter row." if len(parameter_rows) == 1 else f"{len(parameter_rows)} parameter rows."
    check(checks, "Parameter row count", "schema", len(parameter_rows) == 1, parameter_detail)
    check(checks, "Manifest seed", "schema", manifest.get("random_seed") == SEED, f"Manifest seed is {manifest.get('random_seed')}.")
    check(
        checks,
        "Manifest classification",
        "schema",
        manifest.get("data_classification") == "Synthetic" and "not a real trading record" in manifest.get("disclaimer", ""),
        "Manifest carries the synthetic disclaimer.",
    )

    parameters = parameter_rows[0]
    parameter_ok = (
        Decimal(parameters["ReferenceAccountEquity"]) == REFERENCE_EQUITY
        and Decimal(parameters["PlannedRiskPerTrade"]) == PLANNED_RISK
        and Decimal(parameters["AcceptableRiskLow"]) == RISK_LOW
        and Decimal(parameters["AcceptableRiskHigh"]) == RISK_HIGH
        and parameters["PriceTimeZone"] == TIMEZONE
        and int(parameters["GeneratorSeed"]) == SEED
        and parameters["GeneratorVersion"] == VERSION
        and parameters["DataClassification"] == "Synthetic"
        and parameters["Disclaimer"] == DISCLAIMER
    )
    check(checks, "Model parameters", "schema", parameter_ok, "Reference equity, risk budget, seed, timezone, and disclaimer match the locked assumptions.")

    instruments = {}
    instrument_problems = []
    for row in instrument_rows:
        symbol = row["Symbol"]
        spec = PUBLIC_SPECS.get(symbol)
        if spec is None:
            instrument_problems.append(f"Unexpected symbol {symbol}.")
            continue
        point = Decimal(row["PointValue"])
        tick_size = Decimal(row["TickSize"])
        tick_value = Decimal(row["TickValue"])
        commission = Decimal(row["CommissionPerContractRoundTurn"])
        if point != spec["point"] or tick_size != TICK or tick_value != spec["tick_value"]:
            instrument_problems.append(f"{symbol} multipliers do not match the public spec.")
        if tick_value != money(point * tick_size):
            instrument_problems.append(f"{symbol} tick value is not point value times tick size.")
        if commission != spec["commission"]:
            instrument_problems.append(f"{symbol} commission does not match the synthetic assumption.")
        if row["DataClassification"] != "Synthetic" or row["Currency"] != "USD" or row["Exchange"] != "CME":
            instrument_problems.append(f"{symbol} labels are incomplete.")
        instruments[row["InstrumentKey"]] = {
            "symbol": symbol,
            "point": point,
            "commission": commission,
            "underlying": row["Underlying"],
            "product_size": row["ProductSize"],
            "path": spec["path"],
        }
    check(
        checks,
        "Instrument specs",
        "schema",
        not instrument_problems and set(instruments) == {"1", "2", "3", "4"},
        " ".join(instrument_problems) or "ES, MES, NQ, and MNQ match public multipliers and the synthetic commission.",
    )

    strategies = {}
    for row in strategy_rows:
        strategies[row["StrategyKey"]] = row["StrategyName"]
    check(
        checks,
        "Strategy catalog",
        "schema",
        [strategies[key] for key in sorted(strategies, key=int)] == STRATEGY_ORDER,
        "Five teaching setups are present in key order.",
    )
    sessions = {}
    session_names_ok = [row["SessionName"] for row in session_rows] == SESSION_ORDER
    for row in session_rows:
        sessions[row["SessionKey"]] = row["SessionName"]
    check(checks, "Session catalog", "schema", session_names_ok and len(session_rows) == 7, "Seven entry sessions are present in sort order.")

    date_problems = []
    dates = {}
    if len(date_rows) != 365:
        date_problems.append(f"DimDate has {len(date_rows)} rows.")
    previous = None
    for row in date_rows:
        day = date.fromisoformat(row["Date"])
        dates[row["DateKey"]] = day
        if int(row["DateKey"]) != day.year * 10000 + day.month * 100 + day.day:
            date_problems.append(f"Bad date key {row['DateKey']}.")
        if previous is not None and day != previous + timedelta(days=1):
            date_problems.append(f"Gap before {day.isoformat()}.")
        previous = day
        iso = day.isocalendar()
        holiday = HOLIDAYS.get(day, "")
        expected_flags = {
            "Year": str(day.year),
            "MonthNumber": str(day.month),
            "MonthName": MONTH_NAMES[day.month],
            "DayName": DAY_NAMES[day.isoweekday()],
            "DayOfWeekNumber": str(day.isoweekday()),
            "IsoWeek": str(iso.week),
            "IsoYear": str(iso.year),
            "IsWeekend": "true" if day.weekday() >= 5 else "false",
            "IsUSEquityHoliday": "true" if holiday else "false",
            "HolidayName": holiday,
            "IsFuturesTradingDay": "true" if is_futures_trading_day(day) else "false",
            "IsCashSessionDay": "true" if is_cash_session_day(day) else "false",
            "IsScheduledTimeOff": "true" if TIME_OFF_START <= day <= TIME_OFF_END else "false",
            "DataClassification": "Synthetic",
        }
        for column, expected in expected_flags.items():
            if row[column] != expected:
                date_problems.append(f"{day.isoformat()} {column} is {row[column]!r}, expected {expected!r}.")
                break
    if date_rows:
        if date_rows[0]["Date"] != "2025-01-01" or date_rows[-1]["Date"] != "2025-12-31":
            date_problems.append("DimDate does not cover the full 2025 calendar.")
    check(
        checks,
        "Date calendar",
        "schema",
        not date_problems,
        date_problems[0] if date_problems else "365 continuous 2025 dates, holiday flags, futures flags, and the July 14–18 time-off flag match.",
    )
    check(
        checks,
        "Sunday before a Monday holiday",
        "schema",
        not is_futures_trading_day(date(2025, 1, 19)) and is_futures_trading_day(date(2025, 1, 5)),
        "January 19 is closed because January 20 is a holiday. January 5 is an open Sunday evening.",
    )

    path_by_date = {row["Date"]: row for row in path_payload["days"]}
    check(
        checks,
        "Reference path coverage",
        "consistency",
        len(path_by_date) == 365 and path_payload.get("data_classification") == "Synthetic",
        "The audit path has one synthetic reference level per calendar day.",
    )

    trades = []
    row_problems = []
    seen_ids = set()
    for row in fact_raw:
        trade_id = int(row["TradeId"])
        label = row["TradeCode"]
        if trade_id in seen_ids:
            row_problems.append(f"Duplicate {label}.")
        seen_ids.add(trade_id)
        if row["TradeCode"] != f"SYN-2025-{trade_id:04d}":
            row_problems.append(f"{label} code does not match the id.")
        if row["DataClassification"] != "Synthetic":
            row_problems.append(f"{label} is not labeled Synthetic.")
        instrument = instruments.get(row["InstrumentKey"])
        strategy_name = strategies.get(row["StrategyKey"])
        session_name = sessions.get(row["SessionKey"])
        if instrument is None or strategy_name is None or session_name is None:
            row_problems.append(f"{label} has a broken foreign key.")
            continue
        entry_ts = datetime.strptime(row["EntryTimestamp"], "%Y-%m-%d %H:%M:%S")
        exit_ts = datetime.strptime(row["ExitTimestamp"], "%Y-%m-%d %H:%M:%S")
        if exit_ts <= entry_ts:
            row_problems.append(f"{label} does not exit after entry.")
        if int(row["EntryDateKey"]) != entry_ts.year * 10000 + entry_ts.month * 100 + entry_ts.day:
            row_problems.append(f"{label} entry date key does not match the timestamp.")
        if int(row["ExitDateKey"]) != exit_ts.year * 10000 + exit_ts.month * 100 + exit_ts.day:
            row_problems.append(f"{label} exit date key does not match the timestamp.")
        if row["EntryDateKey"] not in dates or row["ExitDateKey"] not in dates:
            row_problems.append(f"{label} date key is outside DimDate.")
        if int(row["EntryHour"]) != entry_ts.hour or int(row["EntryMinute"]) != entry_ts.minute:
            row_problems.append(f"{label} hour or minute does not match the timestamp.")
        hold = int((exit_ts - entry_ts).total_seconds() // 60)
        if int(row["HoldMinutes"]) != hold:
            row_problems.append(f"{label} hold minutes do not match the timestamps.")
        direction = row["Direction"]
        sign = 1 if direction == "Long" else -1 if direction == "Short" else None
        if sign is None or int(row["DirectionSign"]) != sign:
            row_problems.append(f"{label} direction sign does not match direction.")
        quantity = int(row["Quantity"])
        if quantity < 1 or quantity > 40:
            row_problems.append(f"{label} quantity {quantity} is outside 1–40.")
        entry_day = entry_ts.date()
        if entry_day.weekday() == 5 or entry_day in HOLIDAYS or TIME_OFF_START <= entry_day <= TIME_OFF_END:
            row_problems.append(f"{label} is entered on a closed or scheduled-off day.")
        if exit_ts.date().weekday() == 5 or exit_ts.date() in HOLIDAYS:
            row_problems.append(f"{label} exits on a Saturday or holiday.")
        try:
            classified = session_for_entry(entry_ts)
        except ValueError:
            classified = ""
        if classified != session_name:
            row_problems.append(f"{label} session key does not match the entry clock.")
        if session_name not in sessions_open(entry_day):
            row_problems.append(f"{label} session is not open on the entry date.")
        if session_name and exit_ts > session_deadline(session_name, entry_ts):
            row_problems.append(f"{label} exits after the session deadline.")
        if row["ContractCode"] != contract_code(instrument["symbol"], entry_day):
            row_problems.append(f"{label} contract code does not match the roll rule.")
        if Decimal(row["PlannedRisk"]) != PLANNED_RISK:
            row_problems.append(f"{label} planned risk is not 500.00.")
        try:
            entry_ticks = price_ticks(Decimal(row["EntryPrice"]))
            exit_ticks = price_ticks(Decimal(row["ExitPrice"]))
            stop_ticks = price_ticks(Decimal(row["StopPrice"]))
        except ValueError as exc:
            row_problems.append(f"{label} {exc}.")
            continue
        reason = row["ExitReason"]
        if direction == "Long":
            stop_ok = stop_ticks < entry_ticks
            reason_ok = (
                (reason == "Stop" and stop_ticks - 2 <= exit_ticks <= stop_ticks)
                or (reason == "Stop exceeded" and exit_ticks <= stop_ticks - 4)
                or (reason == "Target" and exit_ticks > entry_ticks)
                or (reason in ("Early scratch", "Time stop") and exit_ticks > stop_ticks)
            )
        else:
            stop_ok = stop_ticks > entry_ticks
            reason_ok = (
                (reason == "Stop" and stop_ticks <= exit_ticks <= stop_ticks + 2)
                or (reason == "Stop exceeded" and exit_ticks >= stop_ticks + 4)
                or (reason == "Target" and exit_ticks < entry_ticks)
                or (reason in ("Early scratch", "Time stop") and exit_ticks < stop_ticks)
            )
        if not stop_ok:
            row_problems.append(f"{label} stop is on the wrong side of entry.")
        if not reason_ok:
            row_problems.append(f"{label} exit reason {reason} does not match the fill.")
        adherence_ok = (row["RuleAdherence"] == "Adherent" and row["RuleBreakReason"] == "None") or (
            row["RuleAdherence"] == "Broken" and row["RuleBreakReason"] in REASON_ORDER[1:]
        )
        if not adherence_ok:
            row_problems.append(f"{label} adherence and reason disagree.")
        if reason == "Stop exceeded" and row["RuleBreakReason"] != "Stop not honored":
            row_problems.append(f"{label} exceeded the stop without that reason.")
        gross, commission, net, initial_risk, r_multiple, outcome = economics(
            Decimal(row["EntryPrice"]),
            Decimal(row["ExitPrice"]),
            Decimal(row["StopPrice"]),
            direction,
            quantity,
            instrument["point"],
            instrument["commission"],
        )
        stored_matches = (
            Decimal(row["GrossPnL"]) == gross
            and Decimal(row["Commission"]) == commission
            and Decimal(row["NetPnL"]) == net
            and Decimal(row["InitialRisk"]) == initial_risk
            and Decimal(row["RMultiple"]) == r_multiple
            and row["Outcome"] == outcome
        )
        if not stored_matches:
            row_problems.append(f"{label} stored P&L does not match the recomputation.")
        size_break = row["RuleBreakReason"] in ("Oversized", "Revenge entry")
        if size_break and not initial_risk > RISK_HIGH:
            row_problems.append(f"{label} size break is inside the risk band.")
        if not size_break and not (RISK_LOW <= initial_risk <= RISK_HIGH):
            row_problems.append(f"{label} risk {initial_risk} is outside the adherent band.")
        reference = Decimal(path_by_date[entry_day.isoformat()][instrument["path"]])
        if abs(Decimal(row["EntryPrice"]) - reference) / reference > Decimal("0.004"):
            row_problems.append(f"{label} entry is too far from the daily reference.")
        trades.append(
            {
                "trade_id": trade_id,
                "trade_code": row["TradeCode"],
                "symbol": instrument["symbol"],
                "underlying": instrument["underlying"],
                "product_size": instrument["product_size"],
                "strategy": strategy_name,
                "session": session_name,
                "direction": direction,
                "entry_ts": entry_ts,
                "exit_ts": exit_ts,
                "hold": hold,
                "gross": gross,
                "commission": commission,
                "net": net,
                "initial_risk": initial_risk,
                "r": r_multiple,
                "outcome": outcome,
                "adherence": row["RuleAdherence"],
                "break_reason": row["RuleBreakReason"],
                "exit_reason": row["ExitReason"],
                "quantity": quantity,
            }
        )

    check(
        checks,
        "Row integrity and recomputed P&L",
        "integrity",
        not row_problems and len(trades) == len(fact_raw),
        row_problems[0] if row_problems else f"All {len(trades)} rows recomputed exactly from prices and contract specs.",
    )
    if len(row_problems) > 1:
        check(checks, "Additional row problems", "integrity", False, f"{len(row_problems)} problems. Next: {row_problems[1]}")

    if not trades:
        print("No trades could be recomputed.", file=sys.stderr)
        return 1

    metrics = portfolio_metrics(trades)
    curve = drawdown(trades)
    win_streak = longest_streak(trades, "Win")
    loss_streak = longest_streak(trades, "Loss")
    ordered = sorted(trades, key=lambda trade: (trade["entry_ts"], trade["trade_id"]))
    check(
        checks,
        "Entry span",
        "coverage",
        ordered[0]["entry_ts"].date().month == 1 and ordered[-1]["entry_ts"].date().month == 12,
        f"{ordered[0]['entry_ts'].date().isoformat()} through {ordered[-1]['entry_ts'].date().isoformat()}.",
    )
    check(
        checks,
        "Trade count near 500",
        "coverage",
        450 <= metrics["trade_count"] <= 570,
        f"{metrics['trade_count']} closed trades.",
    )
    check(
        checks,
        "Trade ids are contiguous",
        "integrity",
        {trade["trade_id"] for trade in trades} == set(range(1, len(trades) + 1)),
        "Ids run from 1 through the row count.",
    )
    check(
        checks,
        "Expectancy identity",
        "formula",
        metrics["expectancy"] == metrics["expectancy_from_components"],
        f"Average {metrics['expectancy']} and component form {metrics['expectancy_from_components']}.",
    )
    check(
        checks,
        "Net equals gross minus commission",
        "formula",
        metrics["net"] == money(metrics["gross"] - metrics["commission"]),
        f"Net {metrics['net']}.",
    )
    check(
        checks,
        "Drawdown dollar identity",
        "formula",
        curve["dollars"] == curve["equity_dollars"],
        f"Zero-base drawdown {curve['dollars']} and equity-base drawdown {curve['equity_dollars']}.",
    )
    cross_midnight = sum(1 for trade in trades if trade["entry_ts"].date() != trade["exit_ts"].date())
    check(
        checks,
        "Entry and exit dates can differ",
        "coverage",
        cross_midnight >= 1,
        f"{cross_midnight} trades exit on a later calendar date.",
    )

    by_symbol = slice_rows(trades, lambda trade: trade["symbol"], ["ES", "MES", "NQ", "MNQ"])
    by_strategy = slice_rows(trades, lambda trade: trade["strategy"], STRATEGY_ORDER)
    by_session = slice_rows(trades, lambda trade: trade["session"], SESSION_ORDER)
    by_direction = slice_rows(trades, lambda trade: trade["direction"], ["Long", "Short"])
    by_adherence = slice_rows(trades, lambda trade: trade["adherence"], ["Adherent", "Broken"])
    by_reason = slice_rows(trades, lambda trade: trade["break_reason"], REASON_ORDER)
    by_exit = slice_rows(trades, lambda trade: trade["exit_reason"], EXIT_ORDER)
    by_underlying = slice_rows(trades, lambda trade: trade["underlying"], ["S&P 500", "Nasdaq-100"])
    by_product = slice_rows(trades, lambda trade: trade["product_size"], ["E-mini", "Micro E-mini"])
    by_dow = slice_rows(
        trades,
        lambda trade: DAY_NAMES[trade["entry_ts"].isoweekday()],
        list(DAY_NAMES[1:]),
    )
    by_hour = slice_rows(trades, lambda trade: f"{trade['entry_ts'].hour:02d}")
    by_month = slice_rows(trades, lambda trade: trade["exit_ts"].strftime("%Y-%m"))

    def nets_sum(rows: list[dict]) -> Decimal:
        return money(sum((row["net"] for row in rows), Decimal("0")))

    for name, rows in (
        ("Instrument slices reconcile", by_symbol),
        ("Strategy slices reconcile", by_strategy),
        ("Exit-month slices reconcile", by_month),
    ):
        check(
            checks,
            name,
            "formula",
            nets_sum(rows) == metrics["net"],
            f"Slice net {nets_sum(rows)} versus portfolio net {metrics['net']}.",
        )

    smallest_symbol = min(row["trade_count"] for row in by_symbol)
    smallest_strategy = min(row["trade_count"] for row in by_strategy)
    smallest_session = min(row["trade_count"] for row in by_session)
    check(checks, "All four instruments are used", "coverage", smallest_symbol >= 25, f"Smallest instrument count is {smallest_symbol}.")
    check(checks, "All five strategies are used", "coverage", smallest_strategy >= 40, f"Smallest strategy count is {smallest_strategy}.")
    check(checks, "All seven sessions are used", "coverage", smallest_session >= 15, f"Smallest session count is {smallest_session}.")
    check(
        checks,
        "Both directions are used",
        "coverage",
        all(row["trade_count"] >= 150 for row in by_direction),
        ", ".join(f"{row['slice']} {row['trade_count']}" for row in by_direction),
    )
    negative_months = [row for row in by_month if row["net"] < 0]
    positive_months = [row for row in by_month if row["net"] > 0]
    check(
        checks,
        "Monthly results vary in sign",
        "realism",
        len(negative_months) >= 2 and len(positive_months) >= 3,
        f"{len(positive_months)} positive exit months and {len(negative_months)} negative exit months.",
    )
    january = next(row for row in by_month if row["slice"].endswith("-01"))
    december = next(row for row in by_month if row["slice"].endswith("-12"))
    check(
        checks,
        "January and December both have trades",
        "coverage",
        january["trade_count"] >= 15 and december["trade_count"] >= 15,
        f"January exits {january['trade_count']}, December exits {december['trade_count']}.",
    )
    broken_rate = metrics["broken_count"] / metrics["trade_count"]
    check(
        checks,
        "Imperfect rule adherence",
        "realism",
        Decimal("0.10") <= Decimal(str(broken_rate)) <= Decimal("0.30"),
        f"{metrics['broken_count']} of {metrics['trade_count']} trades break a rule.",
    )
    check(
        checks,
        "Adherent trades have higher expectancy than broken trades",
        "realism",
        metrics["expectancy_adherent"] > metrics["expectancy_broken"],
        f"Adherent {metrics['expectancy_adherent']} versus broken {metrics['expectancy_broken']}.",
    )
    check(
        checks,
        "A visible losing streak and winning streak",
        "realism",
        win_streak["length"] >= 6 and loss_streak["length"] >= 6,
        f"Winning streak {win_streak['length']}, losing streak {loss_streak['length']}.",
    )
    check(
        checks,
        "Drawdown is material",
        "realism",
        curve["dollars"] >= Decimal("2500.00"),
        f"Max drawdown {curve['dollars']}.",
    )
    check(
        checks,
        "Sample is net profitable with a modest profit factor",
        "realism",
        metrics["net"] > 0 and metrics["profit_factor"] is not None and Decimal("1.05") <= metrics["profit_factor"] <= Decimal("1.80"),
        f"Net {fmt_money_text(metrics['net'])}, profit factor {fmt_num(metrics['profit_factor'], '0.001')}.",
    )
    negative_sessions = [row["slice"] for row in by_session if row["net"] < 0]
    check(
        checks,
        "At least one session is a net drag",
        "realism",
        len(negative_sessions) >= 1,
        ", ".join(negative_sessions) or "None.",
    )

    sections = [
        ("By instrument", by_symbol),
        ("By strategy", by_strategy),
        ("By entry session", by_session),
        ("By direction", by_direction),
        ("By rule adherence", by_adherence),
        ("By rule-break reason", by_reason),
        ("By exit reason", by_exit),
        ("By underlying", by_underlying),
        ("By product size", by_product),
        ("By entry day of week", by_dow),
        ("By entry hour", by_hour),
        ("By exit month", by_month),
    ]

    best = max(trades, key=lambda trade: trade["net"])
    worst = min(trades, key=lambda trade: trade["net"])
    hashes = {}
    for path in sorted(SAMPLE_DIR.iterdir()):
        if path.is_file():
            hashes[f"sample-data/{path.name}"] = sha256(path)
    hashes["validation/underlying_reference_path.json"] = sha256(path_file)

    report = build_report(checks, examples, metrics, curve, win_streak, loss_streak, sections, hashes)
    payload = {
        "data_classification": "Synthetic",
        "method": (
            "Recomputed from CSV prices, direction text, quantity, and DimInstrument "
            "point values and commission rates. Stored P&L was not an input."
        ),
        "population": "Full unfiltered journal",
        "definitions": {
            "win_rate": "Wins / (wins + losses). Breakeven trades are excluded.",
            "average_loss": "Mean net P&L of losing trades. The number is negative.",
            "payoff_ratio": "Average win / absolute average loss.",
            "expectancy": "Total net P&L / trade count, including breakeven trades.",
            "profit_factor": "Sum of positive net P&L / absolute sum of negative net P&L.",
            "average_r": "Arithmetic mean of trade R multiples. Each trade has equal weight.",
            "realized_r": "Total net P&L / total initial risk. Dollar-weighted.",
            "max_drawdown": (
                "Largest peak-to-trough decline of cumulative net P&L ordered by "
                "exit timestamp, then TradeId."
            ),
            "simple_return": "Total net P&L / 100000 reference equity. Not time-weighted.",
            "streak": "Consecutive wins or losses in exit order. The other outcome resets the run.",
        },
        "worked_examples": examples,
        "portfolio": json_ready(metrics),
        "drawdown": json_ready(curve),
        "streaks": {"winning": win_streak, "losing": loss_streak},
        "extremes": {
            "best_trade_code": best["trade_code"],
            "best_net": format(best["net"], "f"),
            "worst_trade_code": worst["trade_code"],
            "worst_net": format(worst["net"], "f"),
        },
        "slices": {title: json_ready(rows) for title, rows in sections},
        "checks": checks,
        "hashes": hashes,
    }
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    (VALIDATION_DIR / "expected_values.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    (VALIDATION_DIR / "validation-results.md").write_text(report, encoding="utf-8")

    failed = [item for item in checks if item["status"] == "fail"]
    print(f"Trades {metrics['trade_count']}  Net {fmt_money_text(metrics['net'])}  Checks {len(checks) - len(failed)}/{len(checks)} passed")
    if failed:
        for item in failed:
            print(f"FAIL {item['name']}: {item['detail']}", file=sys.stderr)
        return 1
    print(f"Best {best['trade_code']} {fmt_money_text(best['net'])}  Worst {worst['trade_code']} {fmt_money_text(worst['net'])}")
    print("Wrote validation/expected_values.json and validation/validation-results.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
