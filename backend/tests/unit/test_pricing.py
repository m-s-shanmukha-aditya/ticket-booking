from decimal import Decimal

import pytest

from app.domain.pricing import calculate_total_price


@pytest.mark.parametrize(
    ("unit_price", "tickets", "expected"),
    [
        (Decimal("0.10"), 3, Decimal("0.30")),
        (Decimal("12.50"), 2, Decimal("25.00")),
        (Decimal("0"), 5, Decimal("0")),
    ],
)
def test_calculates_exact_total_price(unit_price, tickets, expected):
    result = calculate_total_price(unit_price, tickets)

    assert isinstance(result, Decimal)
    assert result == expected
