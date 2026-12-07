from decimal import Decimal

from playwright.sync_api import expect

from tests.pages.checkout import CheckoutPage


def assert_order_totals(checkout: CheckoutPage, cart_prices: list[str]) -> None:
    # Use the cart prices so the expected subtotal comes from before checkout.
    subtotal = sum((Decimal(price.removeprefix("$")) for price in cart_prices), Decimal("0"))
    expect(checkout.subtotal).to_have_text(f"Item total: ${subtotal:.2f}")

    expect(checkout.tax).to_be_visible()
    tax = Decimal(checkout.tax.inner_text().removeprefix("Tax: $"))
    expect(checkout.total).to_have_text(f"Total: ${subtotal + tax:.2f}")
