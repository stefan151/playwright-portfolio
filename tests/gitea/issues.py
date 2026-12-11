from playwright.sync_api import Page

from tests.gitea.api import Repository


class IssuePage:
    def __init__(self, page: Page, repository: Repository) -> None:
        self.page = page
        self.new_issue_path = f"{repository.path}/issues/new"
        self.title = page.locator("input[name=title]")
        self.body = page.locator("textarea[name=content]")
        self.submit_button = page.get_by_role("button", name="Create Issue", exact=True)

    def open_form(self) -> None:
        self.page.goto(self.new_issue_path)

    def enter_details(self, title: str, body: str) -> None:
        self.title.fill(title)
        self.body.fill(body)

    def submit(self) -> None:
        self.submit_button.click()
