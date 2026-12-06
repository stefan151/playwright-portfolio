import re

from playwright.sync_api import TimeoutError, expect

from tests.data import Workshop
from tests.pages.catalog import CatalogPage
from tests.pages.confirmation import ConfirmationPage


def assert_shop_is_open(catalog: CatalogPage, workshop: Workshop) -> None:
    expect(catalog.heading(workshop.title)).to_be_visible()
    expect(catalog.product(workshop.product_name)).to_be_visible()
    expect(catalog.quantity(workshop.product_name)).to_be_editable()
    expect(catalog.register_button).to_be_enabled()


def assert_workshop_is_fully_booked(catalog: CatalogPage, product_name: str) -> None:
    sold_out = catalog.product(product_name).get_by_text("FULLY BOOKED", exact=True)
    # The shop caches availability briefly, so waiting on the same page won't update it.
    for _ in range(4):
        catalog.open()
        try:
            sold_out.wait_for(timeout=2000)
            break
        except TimeoutError:
            continue
    expect(sold_out).to_be_visible()
    expect(catalog.quantity(product_name)).to_have_count(0)


def assert_registration_confirmation(
    confirmation: ConfirmationPage, *, product_name: str, quantity: int
) -> str:
    # Checkout completes in the background before the confirmation page opens.
    expect(confirmation.page).to_have_url(
        re.compile(r"/order/[A-Z0-9]{5,16}/[a-zA-Z0-9]+/(?:\?.*)?$"),
        timeout=15000,
    )
    code = confirmation.order_code
    expect(confirmation.thank_you).to_be_visible()
    expect(confirmation.success_message).to_be_visible()
    expect(confirmation.order_heading).to_contain_text(f"Order {code}")
    row = confirmation.product_row(product_name)
    expect(row.get_by_role("cell", name=str(quantity), exact=True)).to_be_visible()
    return code
