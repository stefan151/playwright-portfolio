import pytest
from playwright.sync_api import expect

from tests.pages.catalog import CatalogPage
from tests.validators.ui import assert_order_totals


@pytest.mark.smoke
def test_checkout_shows_the_correct_total_and_confirms_the_order(catalog: CatalogPage) -> None:
    products = ("Sauce Labs Backpack", "Sauce Labs Bike Light")
    for product in products:
        catalog.add_to_cart(product)

    cart = catalog.open_cart()
    prices = [cart.price(product) for product in products]

    checkout = cart.checkout()
    checkout.continue_with("Avery", "Reed", "12345")

    assert_order_totals(checkout, prices)
    checkout.finish()
    expect(checkout.confirmation).to_be_visible()


def test_checkout_requires_a_postal_code(catalog: CatalogPage) -> None:
    catalog.add_to_cart("Sauce Labs Backpack")
    checkout = catalog.open_cart().checkout()
    checkout.continue_with("Avery", "Reed", "")

    expect(checkout.error).to_have_text("Error: Postal Code is required")
    expect(checkout.form).to_be_visible()


def test_checkout_excludes_a_product_removed_from_the_cart(catalog: CatalogPage) -> None:
    kept = "Sauce Labs Bike Light"
    removed = "Sauce Labs Backpack"
    catalog.add_to_cart(kept)
    catalog.add_to_cart(removed)
    cart = catalog.open_cart()
    price = cart.price(kept)

    cart.remove(removed)
    expect(cart.items).to_have_count(1)
    expect(cart.item(kept)).to_be_visible()

    checkout = cart.checkout()
    checkout.continue_with("Avery", "Reed", "12345")
    expect(checkout.items).to_have_count(1)
    expect(checkout.items).to_contain_text(kept)
    assert_order_totals(checkout, [price])
