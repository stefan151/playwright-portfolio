import re

from playwright.sync_api import Page

from tests.pages.confirmation import ConfirmationPage


class CheckoutPage:
    def __init__(self, page: Page):
        self._page = page
        self.email = page.get_by_role("textbox", name=re.compile(r"^Email(?:\s*required)?$"))
        self.invalid_email = self.email.and_(page.locator(":invalid"))
        self.continue_button = page.get_by_role("button", name="Continue", exact=True)
        self.review_heading = page.get_by_role("heading", name="Review order", exact=True)
        self.submit_registration = page.get_by_role(
            "button", name="Submit registration", exact=True
        )

    def continue_with_email(self, email: str) -> None:
        self.email.fill(email)
        self.continue_button.click()

    def confirm(self) -> ConfirmationPage:
        self.submit_registration.click()
        return ConfirmationPage(self._page)
