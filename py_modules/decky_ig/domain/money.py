from dataclasses import dataclass

CENTS_PER_UNIT = 100
DEFAULT_CURRENCY = "EUR"
SYMBOLS = {"EUR": "€"}


@dataclass(frozen=True, slots=True)
class Money:
    """An amount in the smallest unit of a currency; never negative."""

    cents: int
    currency: str = DEFAULT_CURRENCY

    def __post_init__(self) -> None:
        if self.cents < 0:
            message = f"negative amount: {self.cents}"
            raise ValueError(message)

    def format(self) -> str:
        units, remainder = divmod(self.cents, CENTS_PER_UNIT)
        text = f"{units},{remainder:02d}"
        symbol = SYMBOLS.get(self.currency)
        return f"{text}{symbol}" if symbol else f"{text} {self.currency}"
