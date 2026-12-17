from dataclasses import dataclass
from typing import Any

from playwright.sync_api import APIRequestContext, APIResponse, StorageState


@dataclass(frozen=True, repr=False)
class Account:
    username: str
    state: StorageState
    api: APIRequestContext


@dataclass(frozen=True)
class Repository:
    owner: str
    name: str
    id: int

    @property
    def path(self) -> str:
        return f"/{self.owner}/{self.name}"

    @property
    def api_path(self) -> str:
        return f"/api/v1/repos{self.path}"


def require_status(response: APIResponse, status: int, operation: str) -> None:
    assert response.status == status, f"{operation}: expected HTTP {status}, got {response.status}"


def json_object(response: APIResponse, status: int, operation: str) -> dict[str, Any]:
    require_status(response, status, operation)
    assert "application/json" in response.headers.get("content-type", ""), operation
    data = response.json()
    assert isinstance(data, dict), f"{operation}: expected a JSON object"
    return data


def create_issue(api: APIRequestContext, repo: Repository, title: str, body: str) -> dict[str, Any]:
    response = api.post(f"{repo.api_path}/issues", data={"title": title, "body": body})
    return json_object(response, 201, "Create issue")
