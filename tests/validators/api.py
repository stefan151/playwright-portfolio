from decimal import Decimal
from http import HTTPStatus
from typing import Any, TypedDict, cast

from jsonschema import Draft202012Validator
from playwright.sync_api import APIResponse


class OrderPosition(TypedDict):
    item: int
    price: str


class Order(TypedDict):
    code: str
    event: str
    status: str
    testmode: bool
    email: str | None
    total: str
    positions: list[OrderPosition]


class OrderList(TypedDict):
    count: int
    results: list[Order]


ORDER_SCHEMA = {
    "type": "object",
    "required": ["code", "event", "status", "testmode", "email", "total", "positions"],
    "properties": {
        "code": {"type": "string", "minLength": 5, "maxLength": 16},
        "event": {"type": "string", "minLength": 1},
        "status": {"enum": ["n", "p", "e", "c"]},
        "testmode": {"type": "boolean"},
        "email": {"type": ["string", "null"]},
        "total": {"type": "string", "pattern": r"^-?[0-9]+\.[0-9]{2}$"},
        "positions": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["item", "price"],
                "properties": {
                    "item": {"type": "integer", "minimum": 1},
                    "price": {"type": "string", "pattern": r"^-?[0-9]+\.[0-9]{2}$"},
                },
            },
        },
    },
}

ORDER_VALIDATOR = Draft202012Validator(ORDER_SCHEMA)
ORDER_LIST_VALIDATOR = Draft202012Validator(
    {
        "type": "object",
        "required": ["count", "results"],
        "properties": {
            "count": {"type": "integer", "minimum": 0},
            "results": {"type": "array", "items": ORDER_SCHEMA},
        },
    }
)

QUOTA_LIST_VALIDATOR = Draft202012Validator(
    {
        "type": "object",
        "required": ["results"],
        "properties": {
            "results": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["id", "size", "available", "available_number"],
                    "properties": {
                        "id": {"type": "integer", "minimum": 1},
                        "size": {"type": ["integer", "null"], "minimum": 0},
                        "available": {"type": "boolean"},
                        "available_number": {"type": ["integer", "null"]},
                    },
                },
            },
        },
    }
)

POSITION_ERRORS_VALIDATOR = Draft202012Validator(
    {
        "type": "object",
        "required": ["positions"],
        "properties": {
            "positions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"item": {"type": "array", "items": {"type": "string"}}},
                },
            },
        },
    }
)


def assert_status(response: APIResponse, expected: HTTPStatus) -> None:
    assert response.status == expected, (
        f"{response.url} returned {response.status}, expected {expected.value}. "
        f"Body: {response.text()[:500]}"
    )


def read_json(response: APIResponse, expected: HTTPStatus) -> Any:
    assert_status(response, expected)
    media_type = response.headers.get("content-type", "").partition(";")[0].strip().lower()
    assert media_type == "application/json", f"{response.url} returned {media_type!r}"
    return response.json()


def validate_orders(response: APIResponse) -> OrderList:
    payload = read_json(response, HTTPStatus.OK)
    ORDER_LIST_VALIDATOR.validate(payload)
    return cast(OrderList, payload)


def assert_free_order(
    response: APIResponse,
    *,
    status: HTTPStatus,
    event: str,
    email: str,
    product_id: int,
    quantity: int,
) -> Order:
    payload = read_json(response, status)
    ORDER_VALIDATOR.validate(payload)
    order = cast(Order, payload)
    assert order["event"] == event
    assert order["status"] == "p"  # pretix marks a completed free order as paid.
    assert order["testmode"] is True
    assert order["email"] == email
    assert Decimal(order["total"]) == 0
    assert [position["item"] for position in order["positions"]] == [product_id] * quantity
    assert all(Decimal(position["price"]) == 0 for position in order["positions"])
    return order


def assert_quota(
    response: APIResponse, *, quota_id: int, capacity: int, remaining: int
) -> None:
    payload = read_json(response, HTTPStatus.OK)
    QUOTA_LIST_VALIDATOR.validate(payload)
    matches = [quota for quota in payload["results"] if quota["id"] == quota_id]
    assert len(matches) == 1, f"Expected one quota for ID {quota_id}, got {len(matches)}."
    quota = matches[0]
    assert quota["size"] == capacity
    assert quota["available_number"] == remaining
    assert quota["available"] is (remaining > 0)


def assert_capacity_error(response: APIResponse, *, quota_name: str) -> None:
    error = read_json(response, HTTPStatus.BAD_REQUEST)
    POSITION_ERRORS_VALIDATOR.validate(error)
    messages = [message for position in error["positions"] for message in position.get("item", [])]
    expected = f'There is not enough quota available on quota "{quota_name}" to perform the operation.'
    assert expected in messages, messages
