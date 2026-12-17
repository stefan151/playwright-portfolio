from playwright.sync_api import Page, expect


class CheckoutPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.form = page.get_by_role("form", name="Checkout information")
        self.error = page.get_by_test_id("error")
        self.items = page.get_by_test_id("inventory-item")
        self.subtotal = page.get_by_test_id("subtotal-label")
        self.tax = page.get_by_test_id("tax-label")
        self.total = page.get_by_test_id("total-label")
        self.confirmation = page.get_by_role("heading", name="Thank you for your order!")

    def continue_with(self, first_name: str, last_name: str, postal_code: str) -> None:
        for label, value in (
            ("First Name", first_name),
            ("Last Name", last_name),
            ("Zip/Postal Code", postal_code),
        ):
            field = self.form.get_by_role("textbox", name=label)
            field.fill(value)
            expect(field).to_have_value(value)
        self.form.get_by_role("button", name="Continue", exact=True).click()

    def cancel(self) -> None:
        self.page.get_by_role("button", name="Cancel", exact=True).click()

    def finish(self) -> None:
        self.page.get_by_role("button", name="Finish", exact=True).click()
