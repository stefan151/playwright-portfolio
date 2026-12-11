from playwright.sync_api import Page


class LoginPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.form = page.get_by_role("form", name="Login")
        self.error = page.get_by_test_id("error")

    def open(self) -> None:
        self.page.goto("/", wait_until="domcontentloaded")

    def sign_in(self, username: str, password: str) -> None:
        self.form.get_by_role("textbox", name="Username").fill(username)
        self.form.get_by_role("textbox", name="Password").fill(password)
        self.form.get_by_role("button", name="Login", exact=True).click()
