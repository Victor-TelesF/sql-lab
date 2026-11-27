"""Synthetic amortizing contracts and a monthly economy in BRL."""
from calendar import monthrange
from datetime import date
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP, localcontext
from functools import lru_cache

from .common import money, number

VERSION = 1
SCALES = {
    "small": {"portfolios": 12, "contracts": 240},
    "medium": {"portfolios": 100, "contracts": 4000},
    "large": {"portfolios": 1000, "contracts": 40000},
}
CENT = Decimal("0.01")
INDEX_PRECISION = Decimal("0.00000001")
MANDATES = ("nominal", "balanced", "inflation")
INDEXED_PER_TEN = (2, 5, 8)


@lru_cache(maxsize=72)
def month_start(offset):
    year, month = divmod(offset, 12)
    return date(2024 + year, month + 1, 1)


@lru_cache(maxsize=72)
def month_end(offset):
    start = month_start(offset)
    return start.replace(day=monthrange(start.year, start.month)[1])


def month_offset(day):
    return 12 * (day.year - 2024) + day.month - 1


def portfolios(_seed, config):
    for portfolio_id in range(1, config["portfolios"] + 1):
        yield portfolio_id, MANDATES[(portfolio_id - 1) % len(MANDATES)], "BRL"


def economic_months(seed, _config):
    index = Decimal("100.00000000")
    for month in range(36):
        if month < 6:
            regime, rate, floor = "stable", Decimal("0.08"), 20
        elif month < 18:
            regime, rate, floor = "pressure", Decimal("0.14"), 60
        else:
            regime, rate, floor = "easing", Decimal("0.09"), 10

        change = None
        if month:
            basis_points = -10 if month == 25 else floor + number(seed, "finance.inflation", month, 21)
            change = Decimal(basis_points).scaleb(-4)
            index = (index * (1 + change)).quantize(INDEX_PRECISION, rounding=ROUND_HALF_UP)
        yield month_start(month), month_start(month + 1), regime, rate, change, index


def contracts(seed, config):
    per_portfolio = config["contracts"] // config["portfolios"]
    for contract_id in range(1, config["contracts"] + 1):
        portfolio, slot = divmod(contract_id - 1, per_portfolio)
        indexed = slot % 10 < INDEXED_PER_TEN[portfolio % len(MANDATES)]
        kind = "inflation_linked" if indexed else "fixed"
        month = number(seed, "finance.month", contract_id, 24)
        term = (6, 9, 12)[(contract_id - 1) % 3]
        start = month_end(month) if slot % 4 else month_start(month).replace(day=15)
        maturity = month_end(month + term)
        if slot % 5 == 4:
            maturity = maturity.replace(day=15)
        principal = money(100_000 + number(seed, "finance.principal", contract_id, 4_900_001))
        rate_band = number(seed, "finance.coupon", contract_id, 7)
        rate = Decimal((200 if indexed else 600) + rate_band * 50).scaleb(-4)

        # Stable controls cover a regime boundary, short periods and leap day.
        if contract_id == 1:
            start, maturity = date(2024, 6, 15), date(2024, 12, 15)
            principal, rate = Decimal("700.03"), Decimal("0.04")
        elif contract_id == 3:
            start, maturity = date(2024, 1, 31), date(2025, 1, 31)
            principal, rate = Decimal("1200.00"), Decimal("0.10")
        yield contract_id, portfolio + 1, kind, start, maturity, term, principal, rate


@lru_cache(maxsize=512)
def growth(rate, days):
    with localcontext() as context:
        context.prec = 32
        return (1 + rate) ** (Decimal(days) / 365) - 1


def installments(seed, config):
    indices = {start: index for start, _, _, _, _, index in economic_months(seed, config)}
    for contract_id, _, kind, start, maturity, term, principal, rate in contracts(seed, config):
        indexed = kind == "inflation_linked"
        month = month_offset(start)
        first_stub = start != month_end(month)
        periods = term + first_stub
        regular = (principal / periods).quantize(CENT, rounding=ROUND_DOWN)
        previous, balance = start, principal
        base_index = indices[month_start(month)] if indexed else 1
        for period in range(1, periods + 1):
            last = period == periods
            due_month = month + period - first_stub
            due = maturity if last else month_end(due_month)
            amortization = balance if last else regular
            payment_index = indices[month_start(due_month)] if indexed else 1
            nominal_principal = (amortization * payment_index / base_index).quantize(CENT, rounding=ROUND_HALF_UP)
            accrued_interest = balance * growth(rate, (due - previous).days)
            interest = (accrued_interest * payment_index / base_index).quantize(CENT, rounding=ROUND_HALF_UP)
            balance -= amortization
            yield contract_id, period, previous, due, amortization, nominal_principal, interest, balance
            previous = due


TABLES = {
    "portfolios": (portfolios, "portfolio_id, mandate, currency"),
    "economic_months": (economic_months, "valid_from, valid_until, regime, annual_discount_rate, monthly_inflation, price_index"),
    "contracts": (contracts, "contract_id, portfolio_id, kind, originated_on, matures_on, term_months, original_principal, annual_coupon_rate"),
    "installments": (installments, "contract_id, period_no, accrued_from, paid_on, base_amortization, nominal_amortization, nominal_interest, closing_base_balance"),
}
