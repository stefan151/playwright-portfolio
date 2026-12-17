import re
from decimal import ROUND_HALF_UP, Decimal

from playwright.sync_api import expect

from tests.pages.checkout import CheckoutPage

DEMO_TAX_RATE = Decimal("0.08")
CENT = Decimal("0.01")


def read_amount(display: str) -> Decimal:
    match = re.fullmatch(r"\$(\d+\.\d{2})", display.strip())
    assert match is not None, f"Unexpected price format: {display!r}"
    return Decimal(match[1])


def expected_tax(subtotal: Decimal) -> Decimal:
    return (subtotal * DEMO_TAX_RATE).quantize(CENT, rounding=ROUND_HALF_UP)


def assert_order_totals(checkout: CheckoutPage, cart_prices: list[str]) -> None:
    subtotal = sum((read_amount(price) for price in cart_prices), Decimal("0"))
    tax = expected_tax(subtotal)

    expect(checkout.subtotal).to_have_text(f"Item total: ${subtotal:.2f}")
    expect(checkout.tax).to_have_text(f"Tax: ${tax:.2f}")
    expect(checkout.total).to_have_text(f"Total: ${subtotal + tax:.2f}")
