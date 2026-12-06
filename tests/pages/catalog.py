import re

from playwright.sync_api import Locator, Page

from tests.pages.checkout import CheckoutPage


class CatalogPage:
    def __init__(self, page: Page, shop_url: str):
        self._page = page
        self._shop_url = shop_url
        self.register_button = page.get_by_role("button", name="Register", exact=True)

    def open(self) -> None:
        self._page.goto(self._shop_url)

    def product(self, name: str) -> Locator:
        return self._page.get_by_role("article", name=name, exact=True)

    def quantity(self, product_name: str) -> Locator:
        return self.product(product_name).get_by_role("spinbutton", name=product_name, exact=True)

    def heading(self, title: str) -> Locator:
        return self._page.get_by_role("heading", level=1, name=re.compile(rf"^{re.escape(title)}\b"))

    def start_registration(self, product_name: str, quantity: int) -> CheckoutPage:
        self.quantity(product_name).fill(str(quantity))
        self.register_button.click()
        return CheckoutPage(self._page)
