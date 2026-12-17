import pytest
from playwright.sync_api import expect

from tests.pages.catalog import CatalogPage
from tests.pages.login import LoginPage
from tests.settings import DemoAccounts


@pytest.mark.smoke
def test_standard_login_opens_the_catalog(login: LoginPage, demo_accounts: DemoAccounts) -> None:
    login.sign_in(demo_accounts.username, demo_accounts.password)

    expect(CatalogPage(login.page).title).to_have_text("Products")


@pytest.mark.regression
@pytest.mark.parametrize(
    ("account", "message"),
    [
        ("wrong-password", "Username and password do not match"),
        ("locked", "this user has been locked out"),
    ],
    ids=["wrong-password", "locked-account"],
)
def test_login_rejects_an_invalid_session(
    login: LoginPage, demo_accounts: DemoAccounts, account: str, message: str
) -> None:
    if account == "locked":
        login.sign_in(demo_accounts.locked_out_username, demo_accounts.password)
    else:
        login.sign_in(demo_accounts.username, demo_accounts.password + "-invalid")

    expect(login.error).to_contain_text(message)
    expect(login.form).to_be_visible()


@pytest.mark.regression
def test_logout_blocks_direct_access_to_inventory(catalog: CatalogPage) -> None:
    catalog.sign_out()
    expect(LoginPage(catalog.page).form).to_be_visible()

    catalog.page.goto("/inventory.html", wait_until="commit")

    login = LoginPage(catalog.page)
    expect(login.form).to_be_visible()
    expect(login.error).to_contain_text("You can only access")
