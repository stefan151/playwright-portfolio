import os
from typing import Any

import pytest
from playwright.sync_api import Browser, Page, Playwright, expect

from diagnostics import SECRETS, failure_screenshots, remember_secrets, scrub_report
from pages.catalog import CatalogPage
from pages.login import LoginPage
from settings import (
    DEMO_URL,
    Customer,
    DemoAccounts,
    configured_demo_accounts,
    load_local_settings,
)


def pytest_configure(config: pytest.Config):
    load_local_settings()
    for flag in ("--tracing", "--screenshot", "--video"):
        if config.getoption(flag) != "off":
            raise pytest.UsageError(
                f"{flag} records raw browser data. The HTML report includes masked screenshots."
            )


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item: pytest.Function, call: pytest.CallInfo[Any]):
    report = yield
    secrets = item.config.stash.get(SECRETS, set())
    scrub_report(report, secrets)
    browser = item.funcargs.get("browser")
    if report.failed and isinstance(browser, Browser):
        report.extras = getattr(report, "extras", []) + failure_screenshots(browser, secrets)
    return report


@pytest.fixture(scope="session", autouse=True)
def use_sauce_test_ids(playwright: Playwright):
    playwright.selectors.set_test_id_attribute("data-test")


@pytest.fixture(scope="session")
def base_url(pytestconfig: pytest.Config):
    return (
        pytestconfig.getoption("--base-url") or os.getenv("SAUCEDEMO_BASE_URL") or DEMO_URL
    ).rstrip("/")


@pytest.fixture
def login(page: Page):
    login_page = LoginPage(page)
    login_page.open()
    return login_page


@pytest.fixture
def demo_accounts(login: LoginPage, base_url: str, pytestconfig: pytest.Config):
    try:
        accounts = configured_demo_accounts()
    except ValueError as error:
        raise pytest.UsageError(str(error)) from None

    if accounts is None:
        if base_url != DEMO_URL:
            raise pytest.UsageError("Set the demo account variables for a custom SauceDemo URL.")
        accounts = login.published_accounts()

    remember_secrets(
        pytestconfig, accounts.username, accounts.locked_out_username, accounts.password
    )
    return accounts


@pytest.fixture
def catalog(login: LoginPage, demo_accounts: DemoAccounts):
    login.sign_in(demo_accounts.username, demo_accounts.password)
    products = CatalogPage(login.page)
    expect(products.title).to_have_text("Products")
    return products


@pytest.fixture(scope="session")
def customer(pytestconfig: pytest.Config):
    data = Customer.from_env()
    remember_secrets(pytestconfig, data.first_name, data.last_name, data.postal_code)
    return data
