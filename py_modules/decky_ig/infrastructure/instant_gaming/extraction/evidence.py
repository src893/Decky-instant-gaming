from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PageEvidence:
    html: str
    price_cents: int | None
