#!/usr/bin/env python3
"""Generate the synthetic 2025 futures journal for Trading Performance Intelligence.

The output is fictional. It is not a brokerage statement, not a real trading
record, and not historical market data. Prices are a seeded random walk used
only to anchor fills. Contract multipliers and tick sizes follow public CME
equity-index specifications; commissions are a synthetic retail assumption.

Reproducibility
    One ``random.Random`` stream, seed 20251207, CPython's Mersenne Twister.
    Draw order is: daily reference path (ES then NQ), then entry intents in
    calendar order, then outcomes in entry-time order. Do not insert extra
    random draws, and do not run this on a non-CPython interpreter if the
    files must stay byte-for-byte identical.

Run from any working directory:

    python3 projects/trading-intelligence/data/generate_synthetic_trades.py
    python3 projects/trading-intelligence/data/validate_expected_values.py
"""

from __future__ import annotations

import csv
import json
import random
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


GENERATOR_VERSION = "1.0.0"
SEED = 20251207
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
ES_START = Decimal("6000.00")
NQ_START = Decimal("21000.00")
TIMEZONE = "America/New_York"

DISCLAIMER = (
    "Synthetic demonstration data. Not a brokerage statement, not a real trading "
    "record, and not investment advice. Prices are a seeded random walk, not "
    "historical market data."
)

# Public CME equity-index specs. Tick value is point value times tick size.
# Commissions are not exchange fees. They are a fixed synthetic round-turn rate.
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
STRESS_WINDOWS = (
    (date(2025, 4, 7), date(2025, 4, 11)),
    (date(2025, 8, 4), date(2025, 8, 8)),
)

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
MONTH_SHORT = (
    "",
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)
DAY_NAMES = ("", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
DAY_SHORT = ("", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
QUARTER_MONTHS = (3, 6, 9, 12)
MONTH_CODE = {3: "H", 6: "M", 9: "U", 12: "Z"}

# Simulator inputs. Measured results will not match these rates. Do not report
# the inputs as if the report had discovered them.
REGIMES = {
    1: {
        "name": "January range",
        "drift": -0.00015,
        "vol": 0.0088,
        "participation": 0.93,
        "win_adj": -0.02,
        "vol_bias": 0,
        "strategy_adj": {"VWAP Reversion": 0.03, "Opening Range Breakout": -0.03},
    },
    2: {
        "name": "February trend",
        "drift": 0.00070,
        "vol": 0.0080,
        "participation": 0.96,
        "win_adj": 0.03,
        "vol_bias": 0,
        "strategy_adj": {"Trend Continuation": 0.04, "Opening Drive": 0.02},
    },
    3: {
        "name": "March high volatility",
        "drift": 0.00010,
        "vol": 0.0120,
        "participation": 0.94,
        "win_adj": -0.02,
        "vol_bias": 1,
        "strategy_adj": {"Opening Range Breakout": -0.04},
    },
    4: {
        "name": "April disrupted",
        "drift": -0.00090,
        "vol": 0.0135,
        "participation": 0.90,
        "win_adj": -0.04,
        "vol_bias": 1,
        "strategy_adj": {"Trend Continuation": -0.03, "VWAP Reversion": 0.02},
    },
    5: {
        "name": "May lighter participation",
        "drift": 0.00020,
        "vol": 0.0084,
        "participation": 0.80,
        "win_adj": 0.00,
        "vol_bias": 0,
        "strategy_adj": {},
    },
    6: {
        "name": "June mean reversion",
        "drift": 0.00005,
        "vol": 0.0074,
        "participation": 0.92,
        "win_adj": 0.01,
        "vol_bias": -1,
        "strategy_adj": {"VWAP Reversion": 0.05, "Opening Range Breakout": -0.04},
    },
    7: {
        "name": "July quiet",
        "drift": 0.00030,
        "vol": 0.0066,
        "participation": 0.78,
        "win_adj": 0.01,
        "vol_bias": -1,
        "strategy_adj": {},
    },
    8: {
        "name": "August whipsaw",
        "drift": -0.00045,
        "vol": 0.0128,
        "participation": 0.90,
        "win_adj": -0.05,
        "vol_bias": 1,
        "strategy_adj": {"Opening Drive": -0.03, "Trend Continuation": -0.03},
    },
    9: {
        "name": "September trend",
        "drift": 0.00065,
        "vol": 0.0090,
        "participation": 0.95,
        "win_adj": 0.03,
        "vol_bias": 0,
        "strategy_adj": {"Trend Continuation": 0.04},
    },
    10: {
        "name": "October mixed volatility",
        "drift": -0.00010,
        "vol": 0.0110,
        "participation": 0.92,
        "win_adj": -0.01,
        "vol_bias": 1,
        "strategy_adj": {},
    },
    11: {
        "name": "November trend",
        "drift": 0.00080,
        "vol": 0.0080,
        "participation": 0.96,
        "win_adj": 0.04,
        "vol_bias": 0,
        "strategy_adj": {"Trend Continuation": 0.03, "Afternoon Continuation": 0.02},
    },
    12: {
        "name": "December thin participation",
        "drift": 0.00015,
        "vol": 0.0070,
        "participation": 0.72,
        "win_adj": 0.00,
        "vol_bias": -1,
        "strategy_adj": {},
    },
}

ES_STOPS = [20, 24, 28, 32, 36, 40, 48]
NQ_STOPS = [80, 100, 120, 140, 160, 200, 240]
STOP_WEIGHTS = {
    "ES": {
        "low": [14, 18, 20, 18, 14, 10, 6],
        "mid": [8, 12, 16, 18, 18, 16, 12],
        "high": [4, 6, 10, 14, 18, 24, 24],
    },
    "NQ": {
        "low": [16, 22, 20, 16, 12, 8, 6],
        "mid": [10, 16, 18, 18, 16, 12, 10],
        "high": [4, 8, 12, 16, 20, 22, 18],
    },
}

INSTRUMENT_WEIGHTS = (("MES", 34), ("MNQ", 30), ("ES", 22), ("NQ", 14))
SESSION_WEIGHTS = (
    ("Asia Overnight", 7),
    ("London", 9),
    ("Pre-Market", 8),
    ("RTH Open", 27),
    ("RTH Midday", 20),
    ("RTH Afternoon", 23),
    ("After Hours", 6),
)
STRATEGY_WEIGHTS = {
    "Asia Overnight": (
        ("Trend Continuation", 5),
        ("Opening Range Breakout", 3),
        ("VWAP Reversion", 2),
    ),
    "London": (
        ("Opening Range Breakout", 4),
        ("Trend Continuation", 4),
        ("VWAP Reversion", 2),
        ("Opening Drive", 1),
    ),
    "Pre-Market": (
        ("Opening Range Breakout", 3),
        ("VWAP Reversion", 3),
        ("Trend Continuation", 2),
        ("Opening Drive", 2),
    ),
    "RTH Open": (
        ("Opening Drive", 6),
        ("Opening Range Breakout", 3),
        ("Trend Continuation", 2),
        ("VWAP Reversion", 1),
    ),
    "RTH Midday": (
        ("VWAP Reversion", 5),
        ("Trend Continuation", 4),
        ("Afternoon Continuation", 1),
        ("Opening Drive", 1),
    ),
    "RTH Afternoon": (
        ("Afternoon Continuation", 5),
        ("Trend Continuation", 3),
        ("VWAP Reversion", 2),
    ),
    "After Hours": (
        ("Afternoon Continuation", 4),
        ("Trend Continuation", 2),
    ),
}
WEEKDAY_COUNT_WEIGHTS = ((1, 26), (2, 34), (3, 28), (4, 12))
SUNDAY_COUNT_WEIGHTS = ((0, 62), (1, 32), (2, 6))

ADHERENT_MINI_CAP = 4
ADHERENT_MICRO_CAP = 20
BROKEN_MINI_CAP = 6
BROKEN_MICRO_CAP = 40
BASE_BREAK_PROBABILITY = 0.145
HEAT_COEFFICIENT = 0.08
STRESS_WIN_PENALTY = 0.07


@dataclass(frozen=True)
class Instrument:
    key: int
    symbol: str
    name: str
    underlying: str
    path_symbol: str
    product_size: str
    point_value: Decimal
    commission: Decimal

    @property
    def tick_value(self) -> Decimal:
        return (self.point_value * TICK).quantize(MONEY)


@dataclass(frozen=True)
class Strategy:
    key: int
    code: str
    name: str
    family: str
    preferred_session: str
    plan: str
    base_win: float
    targets: tuple[Decimal, ...]
    hold: tuple[int, int]


@dataclass(frozen=True)
class Session:
    key: int
    code: str
    name: str
    sort_order: int
    display_start: str
    display_end: str
    crosses_midnight: bool
    is_rth: bool
    group: str
    entry_start: time
    entry_end: time
    close_time: time
    close_next_day: bool


INSTRUMENTS = (
    Instrument(1, "ES", "E-mini S&P 500", "S&P 500", "ES", "E-mini", Decimal("50"), Decimal("4.50")),
    Instrument(2, "MES", "Micro E-mini S&P 500", "S&P 500", "ES", "Micro E-mini", Decimal("5"), Decimal("1.24")),
    Instrument(3, "NQ", "E-mini Nasdaq-100", "Nasdaq-100", "NQ", "E-mini", Decimal("20"), Decimal("4.50")),
    Instrument(4, "MNQ", "Micro E-mini Nasdaq-100", "Nasdaq-100", "NQ", "Micro E-mini", Decimal("2"), Decimal("1.24")),
)
INSTRUMENT_BY_SYMBOL = {item.symbol: item for item in INSTRUMENTS}

STRATEGIES = (
    Strategy(
        1,
        "OD",
        "Opening Drive",
        "Momentum",
        "RTH Open",
        "Enter in the direction of the first sustained push after the 09:30 ET cash open. Exit at a predefined multiple of initial risk or at the stop.",
        0.49,
        (Decimal("1.25"), Decimal("1.50"), Decimal("1.50"), Decimal("2.00")),
        (8, 40),
    ),
    Strategy(
        2,
        "VWAP",
        "VWAP Reversion",
        "Mean reversion",
        "RTH Midday",
        "Fade a stretched move back toward the session volume-weighted average price during cash hours.",
        0.58,
        (Decimal("0.80"), Decimal("1.00"), Decimal("1.00"), Decimal("1.25")),
        (12, 90),
    ),
    Strategy(
        3,
        "TC",
        "Trend Continuation",
        "Trend",
        "RTH Midday",
        "Enter a pullback in the direction of the session trend and exit at the planned target or stop.",
        0.46,
        (Decimal("1.50"), Decimal("2.00"), Decimal("2.00"), Decimal("2.50")),
        (15, 150),
    ),
    Strategy(
        4,
        "ORB",
        "Opening Range Breakout",
        "Breakout",
        "RTH Open",
        "Enter when price breaks the opening range and exit at the planned target or stop.",
        0.36,
        (Decimal("1.25"), Decimal("1.50"), Decimal("1.75"), Decimal("2.00")),
        (10, 100),
    ),
    Strategy(
        5,
        "AC",
        "Afternoon Continuation",
        "Momentum",
        "RTH Afternoon",
        "Enter a continuation setup in the afternoon and be flat by the cash close.",
        0.50,
        (Decimal("1.00"), Decimal("1.25"), Decimal("1.50"), Decimal("1.75")),
        (10, 75),
    ),
)
STRATEGY_BY_NAME = {item.name: item for item in STRATEGIES}

SESSIONS = (
    Session(1, "ASIA", "Asia Overnight", 1, "18:00", "02:00", True, False, "Overnight", time(18, 0), time(23, 30), time(2, 0), True),
    Session(2, "LONDON", "London", 2, "02:00", "08:00", False, False, "Overnight", time(2, 0), time(7, 45), time(8, 0), False),
    Session(3, "PRE", "Pre-Market", 3, "08:00", "09:30", False, False, "Cash adjacent", time(8, 0), time(9, 15), time(9, 30), False),
    Session(4, "RTH_OPEN", "RTH Open", 4, "09:30", "11:00", False, True, "Regular trading hours", time(9, 30), time(10, 45), time(11, 0), False),
    Session(5, "RTH_MID", "RTH Midday", 5, "11:00", "14:00", False, True, "Regular trading hours", time(11, 0), time(13, 45), time(14, 0), False),
    Session(6, "RTH_AFT", "RTH Afternoon", 6, "14:00", "16:00", False, True, "Regular trading hours", time(14, 0), time(15, 45), time(16, 0), False),
    Session(7, "AFTER", "After Hours", 7, "16:00", "17:00", False, False, "Cash adjacent", time(16, 0), time(16, 45), time(17, 0), False),
)
SESSION_BY_NAME = {item.name: item for item in SESSIONS}


@dataclass
class Intent:
    creation_index: int
    entry_ts: datetime
    session: Session
    strategy: Strategy
    regime: dict
    stress: bool
    seq: int = 0


@dataclass
class Trade:
    trade_id: int
    creation_index: int
    instrument: Instrument
    strategy: Strategy
    session: Session
    entry_ts: datetime
    exit_ts: datetime
    direction: str
    direction_sign: int
    quantity: int
    entry_price: Decimal
    exit_price: Decimal
    stop_price: Decimal
    gross: Decimal
    commission: Decimal
    net: Decimal
    initial_risk: Decimal
    r_multiple: Decimal
    outcome: str
    adherence: str
    break_reason: str
    exit_reason: str
    reference_price: Decimal
    errors: list[str] = field(default_factory=list)


def snap(value: Decimal) -> Decimal:
    ticks = (value / TICK).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return (ticks * TICK).quantize(MONEY)


def price_from_ticks(ticks: int) -> Decimal:
    return (Decimal(ticks) * TICK).quantize(MONEY)


def fmt_money(amount: Decimal) -> str:
    quantized = amount.quantize(MONEY, rounding=ROUND_HALF_UP)
    if quantized == 0:
        quantized = Decimal("0.00")
    return format(quantized, "f")


def fmt_r(amount: Decimal) -> str:
    quantized = amount.quantize(R_QUANT, rounding=ROUND_HALF_UP)
    if quantized == 0:
        quantized = Decimal("0.0000")
    return format(quantized, "f")


def weighted(rng: random.Random, pairs: tuple | list):
    values = [item[0] for item in pairs]
    weights = [item[1] for item in pairs]
    return rng.choices(values, weights=weights, k=1)[0]


def date_key(day: date) -> int:
    return day.year * 10000 + day.month * 100 + day.day


def is_time_off(day: date) -> bool:
    return TIME_OFF_START <= day <= TIME_OFF_END


def is_stress(day: date) -> bool:
    return any(start <= day <= end for start, end in STRESS_WINDOWS)


def is_cash_session_day(day: date) -> bool:
    return day.weekday() < 5 and day not in HOLIDAYS


def is_futures_trading_day(day: date) -> bool:
    if day.weekday() == 5 or day in HOLIDAYS:
        return False
    if day.weekday() == 6:
        return (day + timedelta(days=1)) not in HOLIDAYS
    return True


def market_sessions(day: date) -> list[Session]:
    """Sessions the synthetic calendar treats as open for new entries."""
    if day.weekday() == 5 or day in HOLIDAYS:
        return []
    if day.weekday() == 6:
        if (day + timedelta(days=1)) in HOLIDAYS:
            return []
        return [SESSION_BY_NAME["Asia Overnight"]]
    names = ["London", "Pre-Market", "RTH Open", "RTH Midday", "RTH Afternoon", "After Hours"]
    # Monday through Thursday evening. Friday evening is the weekend halt.
    # The evening before a full holiday is treated as closed.
    if day.weekday() <= 3 and (day + timedelta(days=1)) not in HOLIDAYS:
        names.append("Asia Overnight")
    return [SESSION_BY_NAME[name] for name in names]


def third_friday(year: int, month: int) -> date:
    first = date(year, month, 1)
    offset = (4 - first.weekday()) % 7
    return first + timedelta(days=offset + 14)


def roll_date(year: int, month: int) -> date:
    """Thursday eight days before the third Friday of the contract month."""
    return third_friday(year, month) - timedelta(days=8)


def contract_code(symbol: str, entry_day: date) -> str:
    """Front quarterly month. The roll date itself uses the next contract."""
    candidates = []
    for year in (entry_day.year, entry_day.year + 1):
        for month in QUARTER_MONTHS:
            candidates.append((roll_date(year, month), year, month))
    _, year, month = min(item for item in candidates if entry_day < item[0])
    return f"{symbol}{MONTH_CODE[month]}{year % 100:02d}"


def session_close(session: Session, day: date) -> datetime:
    close_day = day + timedelta(days=1) if session.close_next_day else day
    return datetime.combine(close_day, session.close_time)


def economics(
    entry: Decimal,
    exit_price: Decimal,
    stop: Decimal,
    direction_sign: int,
    quantity: int,
    point_value: Decimal,
    commission_rate: Decimal,
) -> tuple[Decimal, Decimal, Decimal, Decimal, Decimal, str]:
    """Closed-trade economics. Quantity is constant. One round-turn commission."""
    qty = Decimal(quantity)
    gross = (direction_sign * (exit_price - entry) * point_value * qty).quantize(MONEY, rounding=ROUND_HALF_UP)
    commission = (commission_rate * qty).quantize(MONEY, rounding=ROUND_HALF_UP)
    net = (gross - commission).quantize(MONEY, rounding=ROUND_HALF_UP)
    initial_risk = (abs(entry - stop) * point_value * qty).quantize(MONEY, rounding=ROUND_HALF_UP)
    if initial_risk == 0:
        raise ValueError("Initial risk is zero.")
    r_multiple = (net / initial_risk).quantize(R_QUANT, rounding=ROUND_HALF_UP)
    if net > 0:
        outcome = "Win"
    elif net < 0:
        outcome = "Loss"
    else:
        outcome = "Breakeven"
    return gross, commission, net, initial_risk, r_multiple, outcome


def advance_price(
    price: Decimal,
    center: Decimal,
    floor: Decimal,
    ceiling: Decimal,
    drift: float,
    vol: float,
    rng: random.Random,
) -> Decimal:
    shock = rng.gauss(drift, vol)
    if price < center * Decimal("0.82"):
        shock += 0.012
    elif price > center * Decimal("1.28"):
        shock -= 0.012
    shock = max(-0.045, min(0.045, shock))
    factor = Decimal(1) + Decimal(str(round(shock, 6)))
    moved = snap(price * factor)
    if moved < floor:
        return snap(floor)
    if moved > ceiling:
        return snap(ceiling)
    return moved


def build_paths(dates: list[date], rng: random.Random) -> tuple[dict[str, dict[date, Decimal]], list[dict[str, str]]]:
    es = ES_START
    nq = NQ_START
    es_path: dict[date, Decimal] = {}
    nq_path: dict[date, Decimal] = {}
    rows: list[dict[str, str]] = []
    for day in dates:
        regime = REGIMES[day.month]
        if is_cash_session_day(day):
            step = "session"
            es = advance_price(es, ES_START, Decimal("4200"), Decimal("9000"), regime["drift"], regime["vol"], rng)
            nq = advance_price(
                nq,
                NQ_START,
                Decimal("14000"),
                Decimal("34000"),
                regime["drift"] * 1.10,
                regime["vol"] * 1.22,
                rng,
            )
        elif day.weekday() == 6 and (day + timedelta(days=1)) not in HOLIDAYS:
            step = "sunday_gap"
            es = advance_price(es, ES_START, Decimal("4200"), Decimal("9000"), 0.0, 0.0016, rng)
            nq = advance_price(nq, NQ_START, Decimal("14000"), Decimal("34000"), 0.0, 0.0020, rng)
        else:
            step = "carry"
        es_path[day] = es
        nq_path[day] = nq
        rows.append(
            {
                "Date": day.isoformat(),
                "ES": fmt_money(es),
                "NQ": fmt_money(nq),
                "Step": step,
                "SimulatorRegime": regime["name"],
                "DataClassification": "Synthetic",
            }
        )
    return {"ES": es_path, "NQ": nq_path}, rows


def build_intents(dates: list[date], rng: random.Random) -> list[Intent]:
    intents: list[Intent] = []
    creation_index = 0
    for day in dates:
        sessions = market_sessions(day)
        if not sessions or is_time_off(day):
            continue
        regime = REGIMES[day.month]
        stress = is_stress(day)
        if day.weekday() == 6:
            trade_count = weighted(rng, SUNDAY_COUNT_WEIGHTS)
        else:
            # Random draw is consumed on every open weekday, including skipped days.
            participates = rng.random() <= regime["participation"]
            trade_count = weighted(rng, WEEKDAY_COUNT_WEIGHTS) if participates else 0
        available = {session.name for session in sessions}
        session_pairs = [pair for pair in SESSION_WEIGHTS if pair[0] in available]
        for _ in range(trade_count):
            session = SESSION_BY_NAME[weighted(rng, session_pairs)]
            strategy = STRATEGY_BY_NAME[weighted(rng, STRATEGY_WEIGHTS[session.name])]
            start = datetime.combine(day, session.entry_start)
            end = datetime.combine(day, session.entry_end)
            span = int((end - start).total_seconds() // 60)
            entry_ts = start + timedelta(minutes=rng.randrange(span))
            intents.append(
                Intent(
                    creation_index=creation_index,
                    entry_ts=entry_ts,
                    session=session,
                    strategy=strategy,
                    regime=regime,
                    stress=stress,
                )
            )
            creation_index += 1
    # Keep every exit inside the 2025 date table. This drops a Dec 31 evening
    # entry whose session would close after midnight on Jan 1. No random draws.
    year_end = date(2025, 12, 31)
    intents = [
        item
        for item in intents
        if session_close(item.session, item.entry_ts.date()).date() <= year_end
    ]
    intents.sort(key=lambda item: (item.entry_ts, item.creation_index))
    for sequence, intent in enumerate(intents, start=1):
        intent.seq = sequence
    return intents


def psychology(closed: list[Trade]) -> tuple[float, int, int]:
    """State known at a new entry: only trades that have already exited."""
    if not closed:
        return 0.0, 0, 0
    heat = 0.0
    for trade in closed[-6:]:
        if trade.outcome == "Win":
            heat = min(1.0, heat * 0.50 + 0.50)
        elif trade.outcome == "Loss":
            heat = max(-1.0, heat * 0.50 - 0.50)
        else:
            heat *= 0.50
    last = closed[-1].outcome
    if last not in ("Win", "Loss"):
        return heat, 0, 0
    streak = 0
    for trade in reversed(closed):
        if trade.outcome != last:
            break
        streak += 1
    if last == "Win":
        return heat, streak, 0
    return heat, 0, streak


def stop_profile(regime: dict, stress: bool) -> str:
    bias = regime["vol_bias"] + (1 if stress else 0)
    if bias >= 1:
        return "high"
    if bias <= -1:
        return "low"
    return "mid"


def choose_quantity(risk_per_contract: Decimal, size_violation: bool, instrument: Instrument) -> int:
    ideal = (PLANNED_RISK / risk_per_contract).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    ideal_qty = max(1, int(ideal))
    mini = instrument.symbol in ("ES", "NQ")
    if size_violation:
        cap = BROKEN_MINI_CAP if mini else BROKEN_MICRO_CAP
        quantity = min(cap, ideal_qty * 2)
        while risk_per_contract * quantity <= RISK_HIGH and quantity < cap:
            quantity += 1
    else:
        cap = ADHERENT_MINI_CAP if mini else ADHERENT_MICRO_CAP
        quantity = min(cap, ideal_qty)
        while quantity > 1 and risk_per_contract * quantity > RISK_HIGH:
            quantity -= 1
    return max(1, quantity)


def choose_break_reason(rng: random.Random, consecutive_losses: int) -> str:
    if consecutive_losses >= 1:
        pairs = (
            ("Oversized", 30),
            ("Stop not honored", 28),
            ("No valid setup", 22),
            ("Revenge entry", 20),
        )
    else:
        pairs = (
            ("Oversized", 36),
            ("Stop not honored", 34),
            ("No valid setup", 30),
        )
    return weighted(rng, pairs)


def clamp_unit(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def resolve_intents(
    intents: list[Intent],
    paths: dict[str, dict[date, Decimal]],
    rng: random.Random,
) -> list[Trade]:
    resolved: list[Trade] = []
    for intent in intents:
        closed = [trade for trade in resolved if trade.exit_ts <= intent.entry_ts]
        closed.sort(key=lambda trade: (trade.exit_ts, trade.trade_id))
        heat, consecutive_wins, consecutive_losses = psychology(closed)

        break_probability = BASE_BREAK_PROBABILITY
        if consecutive_losses >= 2:
            break_probability += 0.07
        if consecutive_losses >= 3:
            break_probability += 0.09
        if consecutive_wins >= 4:
            break_probability += 0.05
        if intent.stress:
            break_probability += 0.05
        break_probability = clamp_unit(break_probability, 0.05, 0.50)
        broken = rng.random() < break_probability
        break_reason = choose_break_reason(rng, consecutive_losses) if broken else "None"
        adherence = "Broken" if broken else "Adherent"
        size_violation = break_reason in ("Oversized", "Revenge entry")

        instrument = INSTRUMENT_BY_SYMBOL[weighted(rng, INSTRUMENT_WEIGHTS)]
        profile = stop_profile(intent.regime, intent.stress)
        family = instrument.path_symbol
        stop_choices = ES_STOPS if family == "ES" else NQ_STOPS
        stop_distance_ticks = weighted(
            rng,
            list(zip(stop_choices, STOP_WEIGHTS[family][profile])),
        )
        risk_per_contract = Decimal(stop_distance_ticks) * TICK * instrument.point_value
        if (not size_violation) and instrument.symbol in ("ES", "NQ") and risk_per_contract > RISK_HIGH:
            instrument = INSTRUMENT_BY_SYMBOL["MES" if instrument.symbol == "ES" else "MNQ"]
            risk_per_contract = Decimal(stop_distance_ticks) * TICK * instrument.point_value

        long_bias = 0.53
        if intent.regime["drift"] > 0:
            long_bias += 0.06
        elif intent.regime["drift"] < 0:
            long_bias -= 0.07
        if intent.stress and intent.regime["drift"] < 0:
            long_bias -= 0.03
        direction_sign = 1 if rng.random() < clamp_unit(long_bias, 0.36, 0.66) else -1
        direction = "Long" if direction_sign == 1 else "Short"

        reference = paths[instrument.path_symbol][intent.entry_ts.date()]
        noise = Decimal(str(round(rng.uniform(-0.0035, 0.0035), 6)))
        entry_price = snap(reference * (Decimal(1) + noise))
        entry_ticks = int((entry_price / TICK).to_integral_value(rounding=ROUND_HALF_UP))
        quantity = choose_quantity(risk_per_contract, size_violation, instrument)

        win_probability = (
            intent.strategy.base_win
            + intent.regime["win_adj"]
            + intent.regime["strategy_adj"].get(intent.strategy.name, 0.0)
            + HEAT_COEFFICIENT * heat
        )
        if intent.stress:
            win_probability -= STRESS_WIN_PENALTY
        win_probability = clamp_unit(win_probability, 0.20, 0.74)

        # Outcome branch. Each branch documents the exit it is trying to produce.
        # The stored Outcome is still the sign of net P&L after commission.
        if break_reason == "Stop not honored":
            is_win = rng.random() < 0.30
            is_scratch = False
            beyond = not is_win
            target_r = weighted(rng, tuple((value, 1) for value in intent.strategy.targets))
        elif break_reason == "No valid setup":
            is_win = rng.random() < clamp_unit(0.34 + 0.05 * heat, 0.18, 0.48)
            is_scratch = rng.random() < 0.05
            beyond = False
            target_r = Decimal("1.00")
        elif break_reason == "Revenge entry":
            is_win = rng.random() < clamp_unit(win_probability - 0.12, 0.16, 0.62)
            is_scratch = rng.random() < 0.05
            beyond = False
            target_r = weighted(rng, tuple((value, 1) for value in intent.strategy.targets))
        else:
            is_win = rng.random() < win_probability
            is_scratch = rng.random() < (0.10 if intent.stress else 0.07)
            beyond = False
            target_r = weighted(rng, tuple((value, 1) for value in intent.strategy.targets))

        planned_hold = rng.randint(intent.strategy.hold[0], intent.strategy.hold[1])
        close_at = session_close(intent.session, intent.entry_ts.date())
        exit_ts = intent.entry_ts + timedelta(minutes=planned_hold)
        time_stopped = exit_ts > close_at
        if time_stopped:
            exit_ts = close_at
        hold_minutes = int((exit_ts - intent.entry_ts).total_seconds() // 60)
        fraction = Decimal(hold_minutes) / Decimal(planned_hold)

        target_ticks = int((Decimal(stop_distance_ticks) * target_r).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        target_ticks = max(1, target_ticks)
        if is_win and time_stopped and fraction < 1:
            target_ticks = max(1, int((Decimal(target_ticks) * fraction).quantize(Decimal("1"), rounding=ROUND_HALF_UP)))

        if is_scratch:
            scratch_cap = 8 if family == "ES" else 24
            favorable_ticks = rng.randint(-scratch_cap, scratch_cap + 2)
            if favorable_ticks <= -stop_distance_ticks:
                favorable_ticks = -(stop_distance_ticks - 1)
            exit_reason = "Early scratch"
        elif beyond:
            extra = rng.randint(4, 16) if family == "ES" else rng.randint(8, 40)
            favorable_ticks = -(stop_distance_ticks + extra)
            exit_reason = "Stop exceeded"
        elif is_win:
            slip = weighted(rng, ((0, 5), (1, 3), (2, 2)))
            favorable_fill = rng.random() < 0.20
            if time_stopped and fraction < 1:
                favorable_ticks = target_ticks + slip if favorable_fill else target_ticks - slip
                if favorable_ticks <= -stop_distance_ticks:
                    favorable_ticks = -(stop_distance_ticks - 1)
                exit_reason = "Time stop"
            else:
                favorable_ticks = target_ticks + slip if favorable_fill else max(1, target_ticks - slip)
                exit_reason = "Target"
        else:
            slip = weighted(rng, ((0, 5), (1, 3), (2, 2)))
            if time_stopped and fraction < 1:
                adverse = int((Decimal(stop_distance_ticks) * fraction).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
                adverse = max(1, min(stop_distance_ticks, adverse))
                if adverse >= stop_distance_ticks:
                    favorable_ticks = -(stop_distance_ticks + slip)
                    exit_reason = "Stop"
                else:
                    favorable_ticks = -adverse
                    exit_reason = "Time stop"
            else:
                favorable_ticks = -(stop_distance_ticks + slip)
                exit_reason = "Stop"

        exit_ticks = entry_ticks + direction_sign * favorable_ticks
        stop_ticks = entry_ticks - direction_sign * stop_distance_ticks
        if exit_ticks <= 0 or stop_ticks <= 0:
            raise ValueError(f"Non-positive price ticks on intent {intent.seq}.")

        exit_price = price_from_ticks(exit_ticks)
        stop_price = price_from_ticks(stop_ticks)
        gross, commission, net, initial_risk, r_multiple, outcome = economics(
            entry_price,
            exit_price,
            stop_price,
            direction_sign,
            quantity,
            instrument.point_value,
            instrument.commission,
        )
        resolved.append(
            Trade(
                trade_id=intent.seq,
                creation_index=intent.creation_index,
                instrument=instrument,
                strategy=intent.strategy,
                session=intent.session,
                entry_ts=intent.entry_ts,
                exit_ts=exit_ts,
                direction=direction,
                direction_sign=direction_sign,
                quantity=quantity,
                entry_price=entry_price,
                exit_price=exit_price,
                stop_price=stop_price,
                gross=gross,
                commission=commission,
                net=net,
                initial_risk=initial_risk,
                r_multiple=r_multiple,
                outcome=outcome,
                adherence=adherence,
                break_reason=break_reason,
                exit_reason=exit_reason,
                reference_price=reference,
            )
        )
    return resolved


def build_dim_date(dates: list[date]) -> list[dict[str, str]]:
    rows = []
    for day in dates:
        quarter = (day.month - 1) // 3 + 1
        iso = day.isocalendar()
        holiday = HOLIDAYS.get(day, "")
        rows.append(
            {
                "DateKey": str(date_key(day)),
                "Date": day.isoformat(),
                "Year": str(day.year),
                "Quarter": str(quarter),
                "QuarterLabel": f"{day.year} Q{quarter}",
                "MonthNumber": str(day.month),
                "MonthName": MONTH_NAMES[day.month],
                "MonthShort": MONTH_SHORT[day.month],
                "YearMonth": f"{day.year}-{day.month:02d}",
                "IsoWeek": str(iso.week),
                "IsoYear": str(iso.year),
                "DayOfMonth": str(day.day),
                "DayOfWeekNumber": str(day.isoweekday()),
                "DayName": DAY_NAMES[day.isoweekday()],
                "DayShort": DAY_SHORT[day.isoweekday()],
                "IsWeekend": "true" if day.weekday() >= 5 else "false",
                "IsUSEquityHoliday": "true" if holiday else "false",
                "HolidayName": holiday,
                "IsFuturesTradingDay": "true" if is_futures_trading_day(day) else "false",
                "IsCashSessionDay": "true" if is_cash_session_day(day) else "false",
                "IsScheduledTimeOff": "true" if is_time_off(day) else "false",
                "DataClassification": "Synthetic",
            }
        )
    return rows


def build_tables(dates: list[date], trades: list[Trade]) -> dict[str, list[dict[str, str]]]:
    fact_rows = []
    for trade in trades:
        hold = int((trade.exit_ts - trade.entry_ts).total_seconds() // 60)
        fact_rows.append(
            {
                "TradeId": str(trade.trade_id),
                "TradeCode": f"SYN-2025-{trade.trade_id:04d}",
                "DataClassification": "Synthetic",
                "InstrumentKey": str(trade.instrument.key),
                "StrategyKey": str(trade.strategy.key),
                "SessionKey": str(trade.session.key),
                "ContractCode": contract_code(trade.instrument.symbol, trade.entry_ts.date()),
                "EntryDateKey": str(date_key(trade.entry_ts.date())),
                "ExitDateKey": str(date_key(trade.exit_ts.date())),
                "EntryTimestamp": trade.entry_ts.strftime("%Y-%m-%d %H:%M:%S"),
                "ExitTimestamp": trade.exit_ts.strftime("%Y-%m-%d %H:%M:%S"),
                "EntryHour": str(trade.entry_ts.hour),
                "EntryMinute": str(trade.entry_ts.minute),
                "HoldMinutes": str(hold),
                "Direction": trade.direction,
                "DirectionSign": str(trade.direction_sign),
                "Quantity": str(trade.quantity),
                "EntryPrice": fmt_money(trade.entry_price),
                "ExitPrice": fmt_money(trade.exit_price),
                "StopPrice": fmt_money(trade.stop_price),
                "GrossPnL": fmt_money(trade.gross),
                "Commission": fmt_money(trade.commission),
                "NetPnL": fmt_money(trade.net),
                "InitialRisk": fmt_money(trade.initial_risk),
                "PlannedRisk": fmt_money(PLANNED_RISK),
                "RMultiple": fmt_r(trade.r_multiple),
                "Outcome": trade.outcome,
                "RuleAdherence": trade.adherence,
                "RuleBreakReason": trade.break_reason,
                "ExitReason": trade.exit_reason,
            }
        )
    instrument_rows = [
        {
            "InstrumentKey": str(item.key),
            "Symbol": item.symbol,
            "InstrumentName": item.name,
            "AssetClass": "Equity index futures",
            "Underlying": item.underlying,
            "ProductSize": item.product_size,
            "Exchange": "CME",
            "Currency": "USD",
            "TickSize": fmt_money(TICK),
            "TickValue": fmt_money(item.tick_value),
            "PointValue": fmt_money(item.point_value),
            "CommissionPerContractRoundTurn": fmt_money(item.commission),
            "DataClassification": "Synthetic",
        }
        for item in INSTRUMENTS
    ]
    strategy_rows = [
        {
            "StrategyKey": str(item.key),
            "StrategyCode": item.code,
            "StrategyName": item.name,
            "SetupFamily": item.family,
            "HoldingStyle": "Intraday",
            "PreferredSessionName": item.preferred_session,
            "PlanSummary": item.plan,
            "DataClassification": "Synthetic",
        }
        for item in STRATEGIES
    ]
    session_rows = [
        {
            "SessionKey": str(item.key),
            "SessionCode": item.code,
            "SessionName": item.name,
            "SortOrder": str(item.sort_order),
            "StartTimeLocal": item.display_start,
            "EndTimeLocal": item.display_end,
            "CrossesMidnight": "true" if item.crosses_midnight else "false",
            "IsRTH": "true" if item.is_rth else "false",
            "SessionGroup": item.group,
            "DataClassification": "Synthetic",
        }
        for item in SESSIONS
    ]
    parameter_rows = [
        {
            "ParameterKey": "1",
            "ReferenceAccountEquity": fmt_money(REFERENCE_EQUITY),
            "PlannedRiskPerTrade": fmt_money(PLANNED_RISK),
            "AcceptableRiskLow": fmt_money(RISK_LOW),
            "AcceptableRiskHigh": fmt_money(RISK_HIGH),
            "PriceTimeZone": TIMEZONE,
            "GeneratorSeed": str(SEED),
            "GeneratorVersion": GENERATOR_VERSION,
            "DataClassification": "Synthetic",
            "Disclaimer": DISCLAIMER,
        }
    ]
    return {
        "FactTrades": fact_rows,
        "DimDate": build_dim_date(dates),
        "DimInstrument": instrument_rows,
        "DimStrategy": strategy_rows,
        "DimSession": session_rows,
        "ModelParameters": parameter_rows,
    }


def price_ticks(amount: Decimal) -> int:
    quotient = amount / TICK
    integral = quotient.to_integral_value(rounding=ROUND_HALF_UP)
    if quotient != integral:
        raise ValueError(f"{amount} is not on a 0.25 tick.")
    return int(integral)


def self_check(trades: list[Trade], tables: dict[str, list[dict[str, str]]]) -> None:
    """Structural checks before any file is written. The validator repeats them independently."""
    problems: list[str] = []
    seen_ids: set[int] = set()
    previous_entry: datetime | None = None
    for trade in trades:
        label = f"Trade {trade.trade_id}"
        if trade.trade_id in seen_ids or trade.trade_id < 1:
            problems.append(f"{label} has a bad id.")
        seen_ids.add(trade.trade_id)
        if previous_entry is not None and trade.entry_ts < previous_entry:
            problems.append(f"{label} is out of entry order.")
        previous_entry = trade.entry_ts
        if trade.exit_ts <= trade.entry_ts:
            problems.append(f"{label} does not exit after entry.")
        if is_time_off(trade.entry_ts.date()) or trade.entry_ts.date() in HOLIDAYS or trade.entry_ts.weekday() == 5:
            problems.append(f"{label} is entered on a closed or scheduled-off day.")
        if trade.session.name not in {item.name for item in market_sessions(trade.entry_ts.date())}:
            problems.append(f"{label} session is closed on the entry date.")
        close_at = session_close(trade.session, trade.entry_ts.date())
        if trade.exit_ts > close_at:
            problems.append(f"{label} exits after the session close.")
        try:
            entry_ticks = price_ticks(trade.entry_price)
            exit_ticks = price_ticks(trade.exit_price)
            stop_ticks = price_ticks(trade.stop_price)
        except ValueError as exc:
            problems.append(f"{label} {exc}")
            continue
        if trade.direction == "Long":
            if not stop_ticks < entry_ticks:
                problems.append(f"{label} long stop is not below entry.")
            if trade.exit_reason == "Stop" and not (stop_ticks - 2 <= exit_ticks <= stop_ticks):
                problems.append(f"{label} long stop fill is outside the 2-tick band.")
            if trade.exit_reason == "Stop exceeded" and not exit_ticks <= stop_ticks - 4:
                problems.append(f"{label} long stop was not exceeded by 4 ticks.")
            if trade.exit_reason == "Target" and not exit_ticks > entry_ticks:
                problems.append(f"{label} long target is not above entry.")
            if trade.exit_reason in ("Early scratch", "Time stop") and not exit_ticks > stop_ticks:
                problems.append(f"{label} long protective exit ran through the stop.")
        else:
            if not stop_ticks > entry_ticks:
                problems.append(f"{label} short stop is not above entry.")
            if trade.exit_reason == "Stop" and not (stop_ticks <= exit_ticks <= stop_ticks + 2):
                problems.append(f"{label} short stop fill is outside the 2-tick band.")
            if trade.exit_reason == "Stop exceeded" and not exit_ticks >= stop_ticks + 4:
                problems.append(f"{label} short stop was not exceeded by 4 ticks.")
            if trade.exit_reason == "Target" and not exit_ticks < entry_ticks:
                problems.append(f"{label} short target is not below entry.")
            if trade.exit_reason in ("Early scratch", "Time stop") and not exit_ticks < stop_ticks:
                problems.append(f"{label} short protective exit ran through the stop.")
        gross, commission, net, risk, r_multiple, outcome = economics(
            trade.entry_price,
            trade.exit_price,
            trade.stop_price,
            trade.direction_sign,
            trade.quantity,
            trade.instrument.point_value,
            trade.instrument.commission,
        )
        if (gross, commission, net, risk, r_multiple, outcome) != (
            trade.gross,
            trade.commission,
            trade.net,
            trade.initial_risk,
            trade.r_multiple,
            trade.outcome,
        ):
            problems.append(f"{label} stored economics do not match the formula.")
        size_violation = trade.break_reason in ("Oversized", "Revenge entry")
        if size_violation and not trade.initial_risk > RISK_HIGH:
            problems.append(f"{label} size break risk {trade.initial_risk} is inside the band.")
        if not size_violation and not (RISK_LOW <= trade.initial_risk <= RISK_HIGH):
            problems.append(f"{label} risk {trade.initial_risk} is outside the adherent band.")
        if (trade.adherence == "Adherent") != (trade.break_reason == "None"):
            problems.append(f"{label} adherence flag does not match the reason.")
        if trade.exit_reason == "Stop exceeded" and trade.break_reason != "Stop not honored":
            problems.append(f"{label} exceeded stop without that break reason.")
        relative = abs(trade.entry_price - trade.reference_price) / trade.reference_price
        if relative > Decimal("0.004"):
            problems.append(f"{label} entry is {relative} away from the daily reference.")
    expected_ids = set(range(1, len(trades) + 1))
    if seen_ids != expected_ids:
        problems.append("Trade ids are not contiguous from 1.")
    if len(tables["DimDate"]) != 365:
        problems.append("DimDate does not have 365 rows.")
    if problems:
        preview = "\n".join(problems[:25])
        raise ValueError(f"{len(problems)} structural problems.\n{preview}")


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_outputs(tables: dict[str, list[dict[str, str]]], path_rows: list[dict[str, str]]) -> None:
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        write_csv(SAMPLE_DIR / f"{name}.csv", rows)
    manifest = {
        "data_classification": "Synthetic",
        "disclaimer": DISCLAIMER,
        "generator_version": GENERATOR_VERSION,
        "script": "data/generate_synthetic_trades.py",
        "validator_script": "data/validate_expected_values.py",
        "random_seed": SEED,
        "random_implementation": "CPython random.Random (Mersenne Twister)",
        "price_timezone": TIMEZONE,
        "trade_year": 2025,
        "grain": "One closed trade",
        "reference_account_equity": fmt_money(REFERENCE_EQUITY),
        "planned_risk_per_trade": fmt_money(PLANNED_RISK),
        "acceptable_risk_low": fmt_money(RISK_LOW),
        "acceptable_risk_high": fmt_money(RISK_HIGH),
        "starting_reference_prices": {"ES": fmt_money(ES_START), "NQ": fmt_money(NQ_START)},
        "price_model": (
            "Seeded Gaussian random walk snapped to a 0.25 tick. "
            "Not an open, high, low, or close, and not historical market data."
        ),
        "point_values": {item.symbol: fmt_money(item.point_value) for item in INSTRUMENTS},
        "tick_size": fmt_money(TICK),
        "commissions_round_turn_per_contract": {
            item.symbol: fmt_money(item.commission) for item in INSTRUMENTS
        },
        "scheduled_time_off": [TIME_OFF_START.isoformat(), TIME_OFF_END.isoformat()],
        "stress_windows": [
            [start.isoformat(), end.isoformat()] for start, end in STRESS_WINDOWS
        ],
        "contract_roll_rule": (
            "Front quarterly contract (H, M, U, Z). "
            "Roll date is the third Friday of the contract month minus 8 days. "
            "An entry on the roll date uses the next contract."
        ),
        "fact_sort": "TradeId ascending, which is entry timestamp then creation order.",
        "row_counts": {name: len(rows) for name, rows in tables.items()},
        "model_tables": [
            "FactTrades.csv",
            "DimDate.csv",
            "DimInstrument.csv",
            "DimStrategy.csv",
            "DimSession.csv",
            "ModelParameters.csv",
        ],
        "not_a_model_table": ["validation/underlying_reference_path.json"],
    }
    (SAMPLE_DIR / "generation_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    path_payload = {
        "data_classification": "Synthetic",
        "disclaimer": DISCLAIMER,
        "note": (
            "Daily reference levels anchor synthetic entry prices. "
            "They are not settlements and they are not a semantic-model table. "
            "SimulatorRegime is a generator input, not a market classification."
        ),
        "days": path_rows,
    }
    (VALIDATION_DIR / "underlying_reference_path.json").write_text(
        json.dumps(path_payload, indent=2) + "\n",
        encoding="utf-8",
    )


def print_summary(trades: list[Trade]) -> None:
    net = sum((trade.net for trade in trades), Decimal("0"))
    gross = sum((trade.gross for trade in trades), Decimal("0"))
    commission = sum((trade.commission for trade in trades), Decimal("0"))
    wins = sum(1 for trade in trades if trade.outcome == "Win")
    losses = sum(1 for trade in trades if trade.outcome == "Loss")
    broken = sum(1 for trade in trades if trade.adherence == "Broken")
    print(f"Wrote {len(trades)} synthetic trades.")
    print(f"Gross {fmt_money(gross)}  Commission {fmt_money(commission)}  Net {fmt_money(net)}")
    decided = wins + losses
    win_rate = (Decimal(wins) / Decimal(decided) * 100) if decided else Decimal(0)
    print(f"Wins {wins}  Losses {losses}  Win rate {win_rate.quantize(Decimal('0.1'))}%  Broken {broken}")
    print(f"Entry span {trades[0].entry_ts.date()} to {trades[-1].entry_ts.date()}")
    print("Run data/validate_expected_values.py for independent expected values.")


def main() -> int:
    # Calendar pins. If these fail, the holiday and roll comments are stale.
    assert date(2025, 7, 14).weekday() == 0
    assert date(2025, 7, 18).weekday() == 4
    assert date(2025, 4, 7).weekday() == 0
    assert date(2025, 8, 4).weekday() == 0
    assert third_friday(2025, 3) == date(2025, 3, 21)
    assert third_friday(2025, 12) == date(2025, 12, 19)
    dates = [date(2025, 1, 1) + timedelta(days=offset) for offset in range(365)]
    rng = random.Random(SEED)
    paths, path_rows = build_paths(dates, rng)
    intents = build_intents(dates, rng)
    trades = resolve_intents(intents, paths, rng)
    tables = build_tables(dates, trades)
    try:
        self_check(trades, tables)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    write_outputs(tables, path_rows)
    print_summary(trades)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
