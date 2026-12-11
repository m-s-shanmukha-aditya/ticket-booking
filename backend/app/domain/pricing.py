from decimal import Decimal


def calculate_total_price(unit_price: Decimal, tickets: int) -> Decimal:
    """Calculate an exact total using the unit price's decimal precision."""
    return unit_price * tickets
