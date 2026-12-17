from collections.abc import Callable

import pytest
from playwright.sync_api import BrowserContext, StorageState, expect

from tests.pages.catalog import CatalogPage

pytestmark = pytest.mark.regression
BACKPACK = "Sauce Labs Backpack"
BIKE_LIGHT = "Sauce Labs Bike Light"


def test_removing_the_last_product_empties_the_cart(catalog: CatalogPage) -> None:
    catalog.add_to_cart(BACKPACK)
    cart = catalog.open_cart()

    expect(cart.item(BACKPACK)).to_be_visible()
    cart.remove(BACKPACK)

    expect(cart.items).to_have_count(0)
    expect(cart.cart_button).to_have_accessible_name("Cart, empty")


def test_cart_survives_a_refresh_and_return_from_inventory(catalog: CatalogPage) -> None:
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


def test_cached_login_does_not_share_cart_state(
    catalog: CatalogPage,
    observed_context: Callable[..., BrowserContext],
    sauce_url: str,
    sauce_state: StorageState,
) -> None:
    catalog.add_to_cart(BACKPACK)
    context = observed_context(base_url=sauce_url, storage_state=sauce_state)
    other_page = context.new_page()
    other_page.goto("/inventory.html", wait_until="commit")

    original_cart = catalog.open_cart()
    other_catalog = CatalogPage(other_page)
    expect(other_catalog.title).to_have_text("Products")
    other_cart = other_catalog.open_cart()

    expect(original_cart.item(BACKPACK)).to_be_visible()
    expect(other_cart.items).to_have_count(0)
