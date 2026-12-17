import logging
import os
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import (
    Browser,
    BrowserContext,
    Error,
    Page,
    Playwright,
    StorageState,
    expect,
)

from tests.pages.catalog import CatalogPage
from tests.pages.login import LoginPage
from tests.settings import (
    DEMO_URL,
    Customer,
    DemoAccounts,
    configured_demo_accounts,
    load_local_settings,
)
from tests.support.diagnostics import (
    FAILED,
    SECRETS,
    finish_context,
    remember_secrets,
    scrub_report,
)

log = logging.getLogger(__name__)


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--gitea-url", help="URL of a disposable Gitea instance")
    parser.addoption(
        "--update-visual", action="store_true", help="Save a candidate visual baseline to artifacts"
    )


def pytest_configure(config: pytest.Config) -> None:
    load_local_settings()
    for flag in ("--tracing", "--screenshot", "--video"):
        if config.getoption(flag) != "off":
            raise pytest.UsageError(
                f"{flag} records raw browser data. The suite captures filtered failures by default."
            )


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[Any]) -> Any:
    report = yield
    if report.failed:
        item.stash[FAILED] = True
    scrub_report(report, item.config.stash.get(SECRETS, set()))
    return report


@pytest.fixture(scope="session", autouse=True)
def use_sauce_test_ids(playwright: Playwright) -> None:
    playwright.selectors.set_test_id_attribute("data-test")


@pytest.fixture(scope="session")
def sauce_url(pytestconfig: pytest.Config) -> str:
    return (
        pytestconfig.getoption("--base-url") or os.getenv("SAUCEDEMO_BASE_URL") or DEMO_URL
    ).rstrip("/")


@pytest.fixture(scope="session")
def demo_accounts(browser: Browser, sauce_url: str, pytestconfig: pytest.Config) -> DemoAccounts:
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
def customer() -> Customer:
    return Customer.from_env()


@pytest.fixture(scope="session")
def sauce_state(browser: Browser, sauce_url: str, demo_accounts: DemoAccounts) -> StorageState:
    with browser.new_context(base_url=sauce_url) as context:
        page = context.new_page()
        login = LoginPage(page)
        login.open()
        login.sign_in(demo_accounts.username, demo_accounts.password)
        expect(CatalogPage(page).title).to_have_text("Products")
        return context.storage_state()


@pytest.fixture
def observed_context(
    browser: Browser,
    browser_context_args: dict[str, Any],
    request: pytest.FixtureRequest,
    output_path: str,
) -> Iterator[Callable[..., BrowserContext]]:
    contexts: list[tuple[BrowserContext, bool]] = []

    def open_context(*, tracing: bool = True, **options: Any) -> BrowserContext:
        context = browser.new_context(**(browser_context_args | options))
        contexts.append((context, tracing))
        if tracing:
            context.tracing.start(screenshots=False, snapshots=False, sources=False)
        log.info("event=context_open browser=%s", browser.browser_type.name)
        return context

    yield open_context

    failed = request.node.stash.get(FAILED, False)
    for index, (context, tracing) in enumerate(contexts, start=1):
        try:
            finish_context(
                context,
                Path(output_path) / f"context-{index}",
                failed=failed,
                tracing=tracing,
                sensitive=request.config.stash.get(SECRETS, set()),
            )
        except (Error, OSError):
            log.warning("artifact=context status=unavailable context=%d", index)
        finally:
            context.close()


@pytest.fixture
def login(observed_context: Callable[..., BrowserContext], sauce_url: str) -> LoginPage:
    context = observed_context(base_url=sauce_url, tracing=False)
    login_page = LoginPage(context.new_page())
    login_page.open()
    return login_page


@pytest.fixture
def catalog(
    observed_context: Callable[..., BrowserContext], sauce_url: str, sauce_state: StorageState
) -> CatalogPage:
    context = observed_context(base_url=sauce_url, storage_state=sauce_state)
    page: Page = context.new_page()
    # The title shows that inventory is ready while other assets may still be loading.
    page.goto("/inventory.html", wait_until="commit")
    catalog_page = CatalogPage(page)
    expect(catalog_page.title).to_have_text("Products")
    return catalog_page
