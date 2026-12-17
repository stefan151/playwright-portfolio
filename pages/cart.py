from playwright.sync_api import Page

from pages.checkout import CheckoutPage


class CartPage:
    def __init__(self, page: Page):
        self.page = page
        self.items = page.get_by_test_id("inventory-item")
        self.cart_button = page.get_by_test_id("shopping-cart-link")

    def item(self, name: str):
        return self.items.filter(has=self.page.get_by_text(name, exact=True))

    def price(self, name: str):
        return self.item(name).get_by_test_id("inventory-item-price").inner_text()

    def remove(self, name: str):
        self.item(name).get_by_role("button", name="Remove", exact=True).click()

    def checkout(self):
        self.page.get_by_role("button", name="Checkout", exact=True).click()
        return CheckoutPage(self.page)
