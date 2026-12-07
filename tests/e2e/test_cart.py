from playwright.sync_api import expect

from tests.pages.catalog import CatalogPage


def test_removing_the_last_product_empties_the_cart(catalog: CatalogPage) -> None:
    product = "Sauce Labs Backpack"
    catalog.add_to_cart(product)
    cart = catalog.open_cart()

    expect(cart.item(product)).to_be_visible()
    cart.remove(product)

    expect(cart.items).to_have_count(0)
    expect(cart.cart_button).to_have_accessible_name("Cart, empty")
