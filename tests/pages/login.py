from playwright.sync_api import Page


class LoginPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.form = page.get_by_role("form", name="Login")
        self.error = page.get_by_test_id("error")

    def open(self) -> None:
        self.page.goto("/")

    def sign_in(self, username: str = "standard_user") -> None:
        self.form.get_by_role("textbox", name="Username").fill(username)
        self.form.get_by_role("textbox", name="Password").fill("secret_sauce")
        self.form.get_by_role("button", name="Login", exact=True).click()
