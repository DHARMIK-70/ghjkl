"""Indian numbering and INR currency formatting helpers."""

from decimal import Decimal
from typing import Union

from backend.utils.decimal_math import round_money, to_decimal


def format_indian_number(value: Union[int, float, str, Decimal], decimals: int = 2) -> str:
    """Format a number using Indian comma grouping (e.g. 1,00,000.00)."""
    dec = to_decimal(value)
    negative = dec < 0
    dec = abs(dec)
    quant = Decimal("1") if decimals == 0 else Decimal("1." + "0" * decimals)
    rounded = dec.quantize(quant)
    parts = f"{rounded:f}".split(".")
    integer_part = parts[0]
    frac_part = parts[1] if len(parts) > 1 else ""

    if len(integer_part) > 3:
        last_three = integer_part[-3:]
        rest = integer_part[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        grouped = ",".join(reversed(groups)) + "," + last_three
    else:
        grouped = integer_part

    prefix = "-" if negative else ""
    if decimals > 0:
        return f"{prefix}{grouped}.{frac_part}"
    return f"{prefix}{grouped}"


def format_inr(value: Union[int, float, str, Decimal], decimals: int = 2) -> str:
    """Format a value as INR currency string (e.g. ₹1,00,000.00)."""
    dec = round_money(value)
    negative = dec < 0
    formatted = format_indian_number(abs(dec), decimals=decimals)
    return f"-₹{formatted}" if negative else f"₹{formatted}"
