import pytest
from playwright.sync_api import expect

from tests.pages.catalog import CatalogPage
from tests.settings import Customer
from tests.validators.ui import assert_order_totals

BACKPACK = "Sauce Labs Backpack"
BIKE_LIGHT = "Sauce Labs Bike Light"


@pytest.mark.smoke
def test_two_products_can_be_purchased(catalog: CatalogPage, customer: Customer) -> None:
    products = (BACKPACK, BIKE_LIGHT)
    for product in products:
        catalog.add_to_cart(product)

    cart = catalog.open_cart()
    expect(cart.items).to_have_count(len(products))
    prices = [cart.price(product) for product in products]

    checkout = cart.checkout()
    checkout.continue_with(customer.first_name, customer.last_name, customer.postal_code)

    for product in products:
        expect(cart.item(product).get_by_test_id("item-quantity")).to_have_text("1")
    assert_order_totals(checkout, prices)
    checkout.finish()
    expect(checkout.confirmation).to_be_visible()


@pytest.mark.regression
@pytest.mark.parametrize(
    ("values", "message"),
    [
        (("", "Reed", "12345"), "First Name"),
        (("Avery", "", "12345"), "Last Name"),
        (("Avery", "Reed", ""), "Postal Code"),
    ],
    ids=["first-name", "last-name", "postal-code"],
)
def test_checkout_requires_customer_details(
    catalog: CatalogPage, values: tuple[str, str, str], message: str
) -> None:
    catalog.add_to_cart(BACKPACK)
    checkout = catalog.open_cart().checkout()

    checkout.continue_with(*values)

    expect(checkout.error).to_have_text(f"Error: {message} is required")
    expect(checkout.form).to_be_visible()


@pytest.mark.regression
def test_cancelling_checkout_preserves_cart(catalog: CatalogPage) -> None:
    catalog.add_to_cart(BACKPACK)
    cart = catalog.open_cart()

    cart.checkout().cancel()

    expect(cart.page.get_by_test_id("title")).to_have_text("Your Cart")
    expect(cart.item(BACKPACK)).to_be_visible()
    expect(cart.item(BACKPACK).get_by_test_id("item-quantity")).to_have_text("1")


@pytest.mark.regression
def test_checkout_excludes_a_product_removed_from_the_cart(
    catalog: CatalogPage, customer: Customer
) -> None:
    kept = BIKE_LIGHT
    removed = BACKPACK
    catalog.add_to_cart(kept)
    catalog.add_to_cart(removed)
    cart = catalog.open_cart()
    price = cart.price(kept)

    cart.remove(removed)
    expect(cart.items).to_have_count(1)
    expect(cart.item(kept)).to_be_visible()

    checkout = cart.checkout()
    checkout.continue_with(customer.first_name, customer.last_name, customer.postal_code)
    expect(checkout.items).to_have_count(1)
    expect(checkout.items).to_contain_text(kept)
    assert_order_totals(checkout, [price])
