from collections.abc import Mapping

from playwright.sync_api import APIRequestContext, APIResponse


class PretixClient:
    def __init__(self, request: APIRequestContext, organizer: str):
        self._request = request
        self._events_path = f"/api/v1/organizers/{organizer}/events/"

    def create_event(self, data: Mapping[str, object]) -> APIResponse:
        return self._request.post(self._events_path, data=dict(data))

    def update_event(self, event: str, data: Mapping[str, object]) -> APIResponse:
        return self._request.patch(self._event_path(event), data=dict(data))

    def update_settings(self, event: str, data: Mapping[str, object]) -> APIResponse:
        return self._request.patch(self._event_path(event, "settings/"), data=dict(data))

    def delete_event(self, event: str) -> APIResponse:
        return self._request.delete(self._event_path(event))

    def create_product(self, event: str, data: Mapping[str, object]) -> APIResponse:
        return self._request.post(self._event_path(event, "items/"), data=dict(data))

    def create_quota(self, event: str, data: Mapping[str, object]) -> APIResponse:
        return self._request.post(self._event_path(event, "quotas/"), data=dict(data))

    def quotas(self, event: str) -> APIResponse:
        # The list endpoint includes remaining seats when requested.
        return self._request.get(
            self._event_path(event, "quotas/"), params={"with_availability": "true"}
        )

    def create_order(
        self, event: str, data: Mapping[str, object], *, idempotency_key: str | None = None
    ) -> APIResponse:
        headers = {"X-Idempotency-Key": idempotency_key} if idempotency_key else None
        return self._request.post(self._event_path(event, "orders/"), data=dict(data), headers=headers)

    def orders(self, event: str) -> APIResponse:
        return self._request.get(self._event_path(event, "orders/"))

    def order(self, event: str, code: str) -> APIResponse:
        return self._request.get(self._event_path(event, f"orders/{code}/"))

    def delete_order(self, event: str, code: str) -> APIResponse:
        return self._request.delete(self._event_path(event, f"orders/{code}/"))

    def _event_path(self, event: str, resource: str = "") -> str:
        return f"{self._events_path}{event}/{resource}"
