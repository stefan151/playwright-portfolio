import pytest
from playwright.sync_api import expect

from pages.catalog import CatalogPage
from pages.login import LoginPage
from settings import DemoAccounts

pytestmark = pytest.mark.regression
BACKPACK = "Sauce Labs Backpack"
BIKE_LIGHT = "Sauce Labs Bike Light"


def test_removing_the_last_product_empties_the_cart(catalog: CatalogPage):
    catalog.add_to_cart(BACKPACK)
    cart = catalog.open_cart()

    expect(cart.item(BACKPACK)).to_be_visible()
    cart.remove(BACKPACK)

    expect(cart.items).to_have_count(0)
    expect(cart.cart_button).to_have_accessible_name("Cart, empty")


def test_cart_survives_a_refresh_and_return_from_inventory(catalog: CatalogPage):
    for product in (BACKPACK, BIKE_LIGHT):
        catalog.add_to_cart(product)
    cart = catalog.open_cart()
    cart.page.reload()
    expect(cart.items).to_have_count(2)

    cart.remove(BACKPACK)
    cart.page.get_by_role("button", name="Continue Shopping").click()
    catalog.open_cart()

    expect(cart.items).to_have_count(1)
    expect(cart.item(BIKE_LIGHT)).to_be_visible()
    expect(cart.item(BACKPACK)).to_have_count(0)


def test_separate_sessions_have_independent_carts(
    catalog: CatalogPage, demo_accounts: DemoAccounts, new_context
):
    catalog.add_to_cart(BACKPACK)
    original_cart = catalog.open_cart()

    # Sign in with the same account in a second, independent browser session.
    other_page = new_context().new_page()
    login = LoginPage(other_page)
    login.open()
    login.sign_in(demo_accounts.username, demo_accounts.password)
    other_catalog = CatalogPage(other_page)
    expect(other_catalog.title).to_have_text("Products")
    other_cart = other_catalog.open_cart()

    expect(original_cart.item(BACKPACK)).to_be_visible()
    expect(other_cart.items).to_have_count(0)
