import os
from collections.abc import Callable
from typing import Any

import pytest
from playwright.sync_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    StorageState,
    expect,
)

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
def sauce_url(pytestconfig: pytest.Config):
    return (
        pytestconfig.getoption("--base-url") or os.getenv("SAUCEDEMO_BASE_URL") or DEMO_URL
    ).rstrip("/")


@pytest.fixture(scope="session")
def demo_accounts(browser: Browser, sauce_url: str, pytestconfig: pytest.Config):
    try:
        accounts = configured_demo_accounts()
    except ValueError as error:
        raise pytest.UsageError(str(error)) from None

    if accounts is None:
        if sauce_url != DEMO_URL:
            raise pytest.UsageError("Set the demo account variables for a custom SauceDemo URL.")
        # The hosted demo publishes these accounts on its login page.
        with browser.new_context(base_url=sauce_url) as context:
            page = context.new_page()
            page.goto("/", wait_until="domcontentloaded")
            users = page.get_by_test_id("login-credentials").inner_text().splitlines()[1:]
            password = page.get_by_test_id("login-password").inner_text().splitlines()[-1]
        accounts = DemoAccounts(users[0].strip(), users[1].strip(), password.strip())

    remember_secrets(
        pytestconfig, accounts.username, accounts.locked_out_username, accounts.password
    )
    return accounts


@pytest.fixture(scope="session")
def customer(pytestconfig: pytest.Config):
    data = Customer.from_env()
    remember_secrets(pytestconfig, data.first_name, data.last_name, data.postal_code)
    return data


@pytest.fixture(scope="session")
def sauce_state(browser: Browser, sauce_url: str, demo_accounts: DemoAccounts):
    with browser.new_context(base_url=sauce_url) as context:
        page = context.new_page()
        login = LoginPage(page)
        login.open()
        login.sign_in(demo_accounts.username, demo_accounts.password)
        expect(CatalogPage(page).title).to_have_text("Products")
        return context.storage_state()


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict[str, Any], sauce_url: str):
    return {**browser_context_args, "base_url": sauce_url}


@pytest.fixture
def login(page: Page):
    login_page = LoginPage(page)
    login_page.open()
    return login_page


@pytest.fixture
def catalog(new_context: Callable[..., BrowserContext], sauce_state: StorageState):
    context = new_context(storage_state=sauce_state)
    page: Page = context.new_page()
    # The title shows that inventory is ready while other assets may still be loading.
    page.goto("/inventory.html", wait_until="commit")
    catalog_page = CatalogPage(page)
    expect(catalog_page.title).to_have_text("Products")
    return catalog_page
