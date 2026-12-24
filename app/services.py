import re
from decimal import Decimal, InvalidOperation

from app.models import Cut
from app.optimizer import (
    calculate_utilization,
    calculate_waste,
    expand_cuts,
    merge_sort,
    optimize_cuts,
)

MAX_CUTS = 1000
LIMIT_ERROR = "Too many cuts requested. Please limit to 1000 cuts."
CONVERSION_ERROR = (
    "Cut length must be a valid number and quantity must be a whole number."
)


class InvalidInput(ValueError):
    pass


def measurement(raw, *, stock=False, form=False) -> Decimal:
    api_error = "Invalid stock length" if stock else "Invalid cut length"
    try:
        if type(raw) not in (str, int, Decimal):
            raise InvalidOperation
        value = Decimal(raw)
        if (
            value.is_finite()
            and isinstance(raw, str)
            and not re.fullmatch(
                r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?",
                raw.strip(),
            )
        ):
            raise InvalidOperation
    except InvalidOperation:
        message = "Stock length must be a valid number." if stock else CONVERSION_ERROR
        raise InvalidInput(message if form else api_error) from None
    if not value.is_finite() or value <= 0:
        message = (
            "Stock length must be a positive number."
            if stock
            else "Cut lengths must be positive numbers."
        )
        raise InvalidInput(message if form else api_error)
    if value > Decimal("999999.999999") or value.as_tuple().exponent < -6:
        raise InvalidInput(
            "Lengths must be 0.000001 to 999999.999999 with at most six decimal places."
        )
    return value


def validate(stock_raw, rows: list, *, form=False) -> tuple[Decimal, list[Cut]]:
    if not isinstance(rows, list):
        raise InvalidInput("Cuts must be a list")
    if not rows:
        raise InvalidInput(
            "Please enter at least one cut." if form else "Cuts cannot be empty"
        )
    if len(rows) > MAX_CUTS:
        raise InvalidInput(LIMIT_ERROR)
    stock = measurement(stock_raw, stock=True, form=form)
    cuts = []
    total = 0
    for row in rows:
        if not isinstance(row, dict):
            raise InvalidInput("Each cut must be a dictionary")
        quantity = row.get("quantity")
        if row.get("length") is None or quantity is None:
            raise InvalidInput("Cut length and quantity are required")
        length = measurement(row["length"], form=form)
        if length > stock:
            raise InvalidInput(
                "Cut lengths cannot exceed stock length."
                if form
                else "Cut length exceeds stock length"
            )
        if form:
            try:
                if not re.fullmatch(r"[+-]?[0-9]+", quantity.strip()):
                    raise ValueError
                quantity = int(quantity)
            except ValueError:
                raise InvalidInput(CONVERSION_ERROR) from None
        if type(quantity) is not int or quantity <= 0:
            raise InvalidInput(
                "Quantities must be positive integers."
                if form
                else "Invalid cut quantity"
            )
        total += quantity
        if total > MAX_CUTS:
            raise InvalidInput(LIMIT_ERROR)
        cuts.append(Cut(length, quantity))
    return stock, cuts


def solve(stock: Decimal, cuts: list[Cut]) -> tuple[list, dict]:
    expanded = expand_cuts(cuts)
    stocks = optimize_cuts(merge_sort(expanded), stock)
    return stocks, dict(
        stocks_used=len(stocks),
        total_cuts=len(expanded),
        total_cut_length=float(sum(expanded)),
        waste=calculate_waste(stocks, stock),
        utilization=calculate_utilization(stocks, stock),
    )
