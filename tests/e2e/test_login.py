import pytest
from playwright.sync_api import expect

from tests.pages.catalog import CatalogPage
from tests.pages.login import LoginPage
from tests.settings import DemoAccounts


@pytest.mark.smoke
def test_standard_login_opens_the_catalog(login: LoginPage, demo_accounts: DemoAccounts) -> None:
    login.sign_in(demo_accounts.username, demo_accounts.password)

    expect(CatalogPage(login.page).title).to_have_text("Products")


def test_locked_account_stays_on_the_login_page(login: LoginPage, demo_accounts: DemoAccounts) -> None:
    login.sign_in(demo_accounts.locked_out_username, demo_accounts.password)

    expect(login.error).to_contain_text("this user has been locked out")
    expect(login.form).to_be_visible()
