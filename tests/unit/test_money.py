from decimal import Decimal

import pytest

from tests.validators.ui import expected_tax, read_amount

pytestmark = pytest.mark.regression


def test_money_can_be_added_without_float_rounding() -> None:
    assert read_amount("$0.14") + read_amount("$0.28") == Decimal("0.42")


@pytest.mark.parametrize("display", ["$1.239", "EUR 1.23", "$-1.23", "tax $1.23"])
def test_price_parser_rejects_ambiguous_display(display: str) -> None:
    with pytest.raises(AssertionError, match="Unexpected price format"):
        read_amount(display)


@pytest.mark.parametrize(
    ("subtotal", "tax"),
    [("0.06", "0.00"), ("0.07", "0.01"), ("39.98", "3.20"), ("99.99", "8.00")],
)
def test_demo_tax_rounds_to_cents(subtotal: str, tax: str) -> None:
    assert expected_tax(Decimal(subtotal)) == Decimal(tax)
