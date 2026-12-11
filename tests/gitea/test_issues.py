import sqlite3
from collections.abc import Callable
from contextlib import closing
from email import policy
from email.parser import BytesParser
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import BrowserContext, Request, Route, expect

from tests.gitea.api import Account, Repository, create_issue, json_object, require_status
from tests.gitea.issues import IssuePage

pytestmark = [pytest.mark.regression, pytest.mark.gitea]
TITLE = "Export keeps the selected dates"
BODY = "The saved report should use the date range on the filter."


def submitted_issue(request: Request) -> tuple[str | None, str | None]:
    # Gitea submits the editor as multipart form data.
    headers = f"Content-Type: {request.headers['content-type']}\r\nMIME-Version: 1.0\r\n\r\n"
    message = BytesParser(policy=policy.default).parsebytes(
        headers.encode() + (request.post_data_buffer or b"")
    )
    fields = {
        part.get_param("name", header="content-disposition"): part.get_content()
        for part in message.iter_parts()
        if part.get_param("name", header="content-disposition") in {"title", "content"}
    }
    return fields.get("title"), fields.get("content")


def test_create_issue_in_browser_and_read_it_back_through_api(
    issues: IssuePage, owner: Account, repository: Repository
) -> None:
    issues.open_form()
    issues.enter_details(TITLE, BODY)

    with issues.page.expect_response(
        lambda response: (
            response.request.method == "POST"
            and urlsplit(response.url).path == issues.new_issue_path
        )
    ) as submitted:
        issues.submit()

    response = submitted.value
    assert submitted_issue(response.request) == (TITLE, BODY)
    assert response.status == 200

    expect(issues.page.get_by_role("heading", name=TITLE, level=1)).to_be_visible()
    saved = json_object(owner.api.get(f"{repository.api_path}/issues/1"), 200, "Read created issue")
    assert (saved["title"], saved["body"], saved["state"], saved["number"]) == (
        TITLE,
        BODY,
        "open",
        1,
    )


def test_create_issue_handles_unavailable_backend(
    issues: IssuePage, owner: Account, repository: Repository
) -> None:
    issues.open_form()
    issues.enter_details(TITLE, BODY)

    def unavailable(route: Route) -> None:
        if route.request.method == "POST":
            route.fulfill(
                status=503,
                content_type="text/plain",
                body="Issue service unavailable",
            )
        else:
            route.continue_()

    issues.page.route(f"**{issues.new_issue_path}", unavailable)
    issues.submit()

    expect(issues.page.get_by_text("Error 503 Service Unavailable")).to_be_visible()
    expect(issues.title).to_have_value(TITLE)
    response = owner.api.get(f"{repository.api_path}/issues")
    require_status(response, 200, "List issues after blocked submission")
    assert response.json() == []


def test_read_collaborator_can_view_issues_but_cannot_change_repository(
    owner: Account,
    reader: Account,
    repository: Repository,
    observed_context: Callable[..., BrowserContext],
    gitea_url: str,
) -> None:
    issue = create_issue(owner.api, repository, TITLE, BODY)
    profile = json_object(reader.api.get("/api/v1/user"), 200, "Read collaborator profile")
    assert profile["is_admin"] is False
    response = owner.api.put(
        f"{repository.api_path}/collaborators/{reader.username}", data={"permission": "read"}
    )
    require_status(response, 204, "Grant read access")
    issue_number = issue["number"]

    response = reader.api.get(f"{repository.api_path}/issues/{issue_number}")
    assert json_object(response, 200, "Read shared issue")["title"] == TITLE
    denied = reader.api.patch(f"{repository.api_path}", data={"description": "Unexpected edit"})
    require_status(denied, 403, "Deny repository settings update")

    page = observed_context(base_url=gitea_url, storage_state=reader.state).new_page()
    page.goto(f"{repository.path}/issues/{issue_number}")
    expect(page.get_by_role("heading", name=TITLE, level=1)).to_be_visible()
    expect(page.get_by_role("link", name="Settings", exact=True)).to_have_count(0)


def test_api_created_issue_is_stored_in_sqlite(
    owner: Account, repository: Repository, sqlite_path: Path
) -> None:
    issue = create_issue(owner.api, repository, TITLE, BODY)

    with closing(sqlite3.connect(f"{sqlite_path.as_uri()}?mode=ro", uri=True)) as connection:
        stored = connection.execute(
            "SELECT name, content, is_closed FROM issue WHERE id = ? AND repo_id = ?",
            (issue["id"], repository.id),
        ).fetchone()

    assert stored == (TITLE, BODY, 0)
