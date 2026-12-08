import pytest
from playwright.sync_api import Page, Playwright

from tests.pages.catalog import CatalogPage
from tests.pages.login import LoginPage
from tests.settings import DemoAccounts, read_demo_accounts


@pytest.fixture(scope="session")
def demo_accounts() -> DemoAccounts:
    try:
        return read_demo_accounts()
    except ValueError as error:
        raise pytest.UsageError(str(error)) from None


@pytest.fixture(scope="session", autouse=True)
def use_sauce_test_ids(playwright: Playwright) -> None:
    playwright.selectors.set_test_id_attribute("data-test")


@pytest.fixture
def login(page: Page) -> LoginPage:
    login_page = LoginPage(page)
    login_page.open()
    return login_page


@pytest.fixture
def catalog(login: LoginPage, demo_accounts: DemoAccounts) -> CatalogPage:
    login.sign_in(demo_accounts.username, demo_accounts.password)
    return CatalogPage(login.page)
