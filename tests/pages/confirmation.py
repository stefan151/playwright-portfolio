import re
from urllib.parse import urlsplit

from playwright.sync_api import Locator, Page


class ConfirmationPage:
    def __init__(self, page: Page):
        self.page = page
        self.thank_you = page.get_by_role("heading", name="Thank you!", exact=True)
        self.order_heading = page.get_by_role("heading", name=re.compile(r"^Order [A-Z0-9]+"))
        self.success_message = page.get_by_text(
            "Your order has been processed successfully! See below for details.", exact=True
        )
        self._order_items = page.get_by_role("table", name="Your cart", exact=True)

    def product_row(self, name: str) -> Locator:
        return self._order_items.get_by_role("row").filter(
            has=self.page.get_by_role("cell", name=name, exact=True)
        )

    @property
    def order_code(self) -> str:
        return urlsplit(self.page.url).path.rstrip("/").split("/")[-2]
