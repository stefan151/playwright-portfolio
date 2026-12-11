import logging
import os
from base64 import b64encode
from collections.abc import Callable, Iterator
from pathlib import Path
from secrets import token_urlsafe
from uuid import uuid4

import pytest
from playwright.sync_api import APIRequestContext, Browser, BrowserContext, Playwright, expect

from tests.gitea.api import Account, Repository, json_object, require_status
from tests.gitea.issues import IssuePage
from tests.support.diagnostics import remember_secrets

log = logging.getLogger(__name__)


@pytest.fixture(scope="session")
def gitea_url(pytestconfig: pytest.Config) -> str:
    url = pytestconfig.getoption("--gitea-url") or os.getenv("GITEA_BASE_URL")
    if not url:
        pytest.skip("Start the disposable Gitea instance and set --gitea-url.")
    return url.rstrip("/")


@pytest.fixture(scope="session")
def account_factory(
    browser: Browser, playwright: Playwright, gitea_url: str, pytestconfig: pytest.Config
) -> Iterator[Callable[[], Account]]:
    clients: list[APIRequestContext] = []

    def register() -> Account:
        username = f"shopqa-{uuid4().hex[:12]}"
        password = token_urlsafe(24)
        basic = b64encode(f"{username}:{password}".encode()).decode()
        remember_secrets(pytestconfig, username, password, basic)

        # This signup runs outside the failure recorder. Every worker owns its accounts.
        with browser.new_context(base_url=gitea_url) as context:
            page = context.new_page()
            page.goto("/user/sign_up")
            registration = page.get_by_role("main", name="Register")
            registration.get_by_role("textbox", name="Username").fill(username)
            registration.get_by_role("textbox", name="Email Address").fill(
                f"{username}@example.test"
            )
            registration.locator("[name=password]").fill(password)
            registration.locator("[name=retype]").fill(password)
            registration.get_by_role("button", name="Register Account").click()
            expect(page).to_have_url(f"{gitea_url}/")
            state = context.storage_state()
            remember_secrets(pytestconfig, *(cookie["value"] for cookie in state["cookies"]))

        auth = playwright.request.new_context(
            base_url=gitea_url,
            http_credentials={"username": username, "password": password, "send": "always"},
            timeout=10_000,
        )
        try:
            response = auth.post(
                f"/api/v1/users/{username}/tokens",
                data={
                    "name": "portfolio-tests",
                    "scopes": ["write:user", "write:repository", "write:issue"],
                },
            )
            token = json_object(response, 201, "Create test API token")["sha1"]
        finally:
            auth.dispose()
        remember_secrets(pytestconfig, token)
        api = playwright.request.new_context(
            base_url=gitea_url,
            extra_http_headers={"Authorization": f"token {token}"},
            timeout=10_000,
        )
        clients.append(api)
        log.info("event=gitea_account_created")
        return Account(username, state, api)

    yield register

    for client in clients:
        client.dispose()


@pytest.fixture(scope="session")
def owner(account_factory: Callable[[], Account]) -> Account:
    return account_factory()


@pytest.fixture(scope="session")
def reader(owner: Account, account_factory: Callable[[], Account]) -> Account:
    # Gitea grants the first registered account site admin. The reader is always created later.
    return account_factory()


@pytest.fixture
def repository(owner: Account) -> Iterator[Repository]:
    name = f"issues-{uuid4().hex[:12]}"
    response = owner.api.post(
        "/api/v1/user/repos", data={"name": name, "private": True, "auto_init": True}
    )
    data = json_object(response, 201, "Create private repository")
    repo = Repository(owner.username, name, data["id"])
    log.info("event=gitea_repository_created repo_id=%d", repo.id)
    try:
        yield repo
    finally:
        response = owner.api.delete(repo.api_path)
        require_status(response, 204, "Delete test repository")


@pytest.fixture
def issues(
    observed_context: Callable[..., BrowserContext],
    owner: Account,
    repository: Repository,
    gitea_url: str,
) -> IssuePage:
    context = observed_context(
        base_url=gitea_url,
        storage_state=owner.state,
        viewport={"width": 1280, "height": 900},
        device_scale_factor=1,
        color_scheme="light",
        reduced_motion="reduce",
        locale="en-US",
    )
    return IssuePage(context.new_page(), repository)


@pytest.fixture(scope="session")
def sqlite_path() -> Path:
    value = os.getenv("GITEA_DB_PATH")
    if not value:
        pytest.skip("Set GITEA_DB_PATH to test the disposable SQLite database.")
    path = Path(value).resolve()
    assert path.is_file(), "The configured Gitea database does not exist"
    return path
