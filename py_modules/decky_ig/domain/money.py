from dataclasses import dataclass

from decky_ig.domain.market import Currency

CENTS_PER_UNIT = 100
SYMBOLS: dict[str, str] = {Currency.EUR: "€"}
# Currencies written like "$12.34"; every other one is "12,34 CODE" (or "12,34€").
PREFIX_SYMBOLS: dict[str, str] = {
    Currency.USD: "$",
    Currency.GBP: "£",
    Currency.CAD: "C$",
    Currency.AUD: "A$",
    Currency.BRL: "R$",
}


@dataclass(frozen=True, slots=True)
class Money:
    """An amount in the smallest unit of a currency; never negative."""

    cents: int
    currency: str

    def __post_init__(self) -> None:
        if self.cents < 0:
            message = f"negative amount: {self.cents}"
            raise ValueError(message)

    def format(self) -> str:
        units, remainder = divmod(self.cents, CENTS_PER_UNIT)
        prefix = PREFIX_SYMBOLS.get(self.currency)
        if prefix:
            return f"{prefix}{units}.{remainder:02d}"
        text = f"{units},{remainder:02d}"
        symbol = SYMBOLS.get(self.currency)
        return f"{text}{symbol}" if symbol else f"{text} {self.currency}"
