"""Decimal arithmetic helpers preserving financial precision until display."""

from decimal import Decimal, ROUND_HALF_UP, getcontext
from typing import Union

getcontext().prec = 28

NumberLike = Union[int, float, str, Decimal]
TWO_DP = Decimal("0.01")
FOUR_DP = Decimal("0.0001")
ZERO = Decimal("0")
ONE = Decimal("1")
TWELVE = Decimal("12")
HUNDRED = Decimal("100")


def to_decimal(value: NumberLike) -> Decimal:
    """Convert int, float, str, or Decimal safely to Decimal."""
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def round_money(value: NumberLike) -> Decimal:
    """Round monetary amount to 2 decimal places using ROUND_HALF_UP."""
    return to_decimal(value).quantize(TWO_DP, rounding=ROUND_HALF_UP)


def round_rate(value: NumberLike) -> Decimal:
    """Round percentage or ratio to 2 decimal places."""
    return to_decimal(value).quantize(TWO_DP, rounding=ROUND_HALF_UP)


def money_float(value: NumberLike) -> float:
    """Convert rounded monetary Decimal to float for JSON API payloads."""
    return float(round_money(value))


def dec_pow(base: Decimal, exp: int) -> Decimal:
    """Compute integer power of Decimal accurately."""
    if exp == 0:
        return ONE
    if exp < 0:
        return ONE / dec_pow(base, -exp)
    return base ** exp
