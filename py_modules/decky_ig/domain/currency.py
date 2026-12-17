"""Converting an amount from one currency to another."""

from collections.abc import Mapping
from decimal import ROUND_HALF_UP, Decimal

from decky_ig.domain.money import Money

ONE = Decimal(1)


def convert(money: Money, target: str, rates: Mapping[str, Decimal]) -> Money:
    """`money` in `target`, using rates all expressed against one same base.

    An amount that cannot be converted (unknown currency) is returned untouched,
    still labelled with its own currency, never mislabelled.
    """
    source, wanted = rates.get(money.currency), rates.get(target)
    if money.currency == target or not source or not wanted:
        return money
    cents = (Decimal(money.cents) * wanted / source).quantize(ONE, ROUND_HALF_UP)
    return Money(int(cents), target)
