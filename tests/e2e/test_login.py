import pytest
from playwright.sync_api import expect

from tests.pages.catalog import CatalogPage
from tests.pages.login import LoginPage


@pytest.mark.smoke
def test_standard_user_can_open_the_catalog(login: LoginPage) -> None:
    login.sign_in()

    expect(CatalogPage(login.page).title).to_have_text("Products")


def test_locked_out_user_stays_on_the_login_page(login: LoginPage) -> None:
    login.sign_in("locked_out_user")

    expect(login.error).to_contain_text("this user has been locked out")
    expect(login.form).to_be_visible()
