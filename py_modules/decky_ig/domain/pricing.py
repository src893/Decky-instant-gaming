CENTS_PER_EURO = 100


def format_price(cents: int) -> str:
    euros, remainder = divmod(cents, CENTS_PER_EURO)
    return f"{euros},{remainder:02d}€"
