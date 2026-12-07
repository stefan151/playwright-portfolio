import pytest
from playwright.sync_api import Page, Playwright

from tests.pages.catalog import CatalogPage
from tests.pages.login import LoginPage


@pytest.fixture(scope="session", autouse=True)
def use_sauce_test_ids(playwright: Playwright) -> None:
    playwright.selectors.set_test_id_attribute("data-test")


@pytest.fixture
def login(page: Page) -> LoginPage:
    login_page = LoginPage(page)
    login_page.open()
    return login_page


@pytest.fixture
def catalog(login: LoginPage) -> CatalogPage:
    login.sign_in()
    return CatalogPage(login.page)
