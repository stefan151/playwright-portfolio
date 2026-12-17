from playwright.sync_api import Page

from settings import DemoAccounts


class LoginPage:
    def __init__(self, page: Page):
        self.page = page
        self.form = page.get_by_role("form", name="Login")
        self.error = page.get_by_test_id("error")

    def open(self):
        self.page.goto("/", wait_until="domcontentloaded")

    def published_accounts(self):
        """The public demo lists the standard and locked users first."""
        users = self.page.get_by_test_id("login-credentials").inner_text().splitlines()[1:]
        password = self.page.get_by_test_id("login-password").inner_text().splitlines()[-1]
        return DemoAccounts(users[0].strip(), users[1].strip(), password.strip())

    def sign_in(self, username: str, password: str):
        self.form.get_by_role("textbox", name="Username").fill(username)
        self.form.get_by_role("textbox", name="Password").fill(password)
        self.form.get_by_role("button", name="Login", exact=True).click()
