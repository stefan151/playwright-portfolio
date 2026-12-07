from playwright.sync_api import Locator, Page

from tests.pages.checkout import CheckoutPage


class CartPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.items = page.get_by_test_id("inventory-item")
        self.cart_button = page.get_by_test_id("shopping-cart-link")

    def item(self, name: str) -> Locator:
        return self.items.filter(has=self.page.get_by_text(name, exact=True))

    def price(self, name: str) -> str:
        return self.item(name).get_by_test_id("inventory-item-price").inner_text()

    def remove(self, name: str) -> None:
        self.item(name).get_by_role("button", name="Remove", exact=True).click()

    def checkout(self) -> CheckoutPage:
        self.page.get_by_role("button", name="Checkout", exact=True).click()
        return CheckoutPage(self.page)
