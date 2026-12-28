"""Common unit economics. Supply comparable periods, currencies and allocations."""
from collections.abc import Iterable
from decimal import Decimal


def gross_profit(revenue: Decimal, allocated_cost: Decimal) -> Decimal:
    return revenue - allocated_cost


def contribution_margin(revenue: Decimal, variable_cost: Decimal) -> Decimal:
    if revenue == 0:
        raise ValueError("Undefined margin at zero revenue")
    return (revenue - variable_cost) / revenue


def cac(acquisition_spend: Decimal, new_customers: int) -> Decimal:
    if new_customers <= 0:
        raise ValueError("Expected a positive customer count")
    return acquisition_spend / new_customers


def cohort(periods: Iterable[tuple[Decimal, Decimal]], acquisition: Decimal
           ) -> tuple[Decimal, int | None]:
    """Return net contribution and first break-even period (1-based), if reached."""
    balance = -acquisition
    payback = None
    for number, (revenue, variable_cost) in enumerate(periods, 1):
        balance += revenue - variable_cost
        if payback is None and balance >= 0:
            payback = number
    return balance, payback
