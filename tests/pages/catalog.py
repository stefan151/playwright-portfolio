from playwright.sync_api import Page

from tests.pages.cart import CartPage


class CatalogPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.title = page.get_by_test_id("title")
        self.products = page.get_by_test_id("inventory-item")

    def add_to_cart(self, name: str) -> None:
        product = self.products.filter(has=self.page.get_by_text(name, exact=True))
        product.get_by_role("button", name="Add to cart", exact=True).click()

    def open_cart(self) -> CartPage:
        self.page.get_by_test_id("shopping-cart-link").click()
        return CartPage(self.page)
