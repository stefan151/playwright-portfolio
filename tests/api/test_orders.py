from http import HTTPStatus
from uuid import uuid4

from tests.clients.pretix import PretixClient
from tests.data import Workshop
from tests.validators.api import (
    assert_capacity_error,
    assert_free_order,
    assert_quota,
    read_json,
    validate_orders,
)


def test_quota_reflects_seeded_capacity(pretix: PretixClient, workshop: Workshop) -> None:
    assert_quota(
        pretix.quotas(workshop.slug),
        quota_id=workshop.quota_id,
        capacity=workshop.capacity,
        remaining=workshop.capacity,
    )


def test_replaying_create_order_does_not_consume_a_second_ticket(
    pretix: PretixClient, workshop: Workshop
) -> None:
    email = "avery@example.com"
    payload = {
        "email": email, "testmode": True, "positions": [{"item": workshop.product_id}]
    }
    key = uuid4().hex

    order = assert_free_order(
        pretix.create_order(workshop.slug, payload, idempotency_key=key),
        status=HTTPStatus.CREATED,
        event=workshop.slug,
        email=email,
        product_id=workshop.product_id,
        quantity=1,
    )
    replay = read_json(
        pretix.create_order(workshop.slug, payload, idempotency_key=key),
        HTTPStatus.CREATED,
    )

    assert replay == order
    orders = validate_orders(pretix.orders(workshop.slug))
    assert orders["count"] == 1
    assert [entry["code"] for entry in orders["results"]] == [order["code"]]
    assert_quota(
        pretix.quotas(workshop.slug),
        quota_id=workshop.quota_id,
        capacity=workshop.capacity,
        remaining=1,
    )


def test_over_capacity_order_is_rejected_without_changing_inventory(
    pretix: PretixClient, workshop: Workshop
) -> None:
    response = pretix.create_order(
        workshop.slug,
        {
            "email": "avery@example.com",
            "testmode": True,
            "positions": [{"item": workshop.product_id} for _ in range(workshop.capacity + 1)],
        },
    )

    assert_capacity_error(response, quota_name=workshop.quota_name)
    assert validate_orders(pretix.orders(workshop.slug))["count"] == 0
    assert_quota(
        pretix.quotas(workshop.slug),
        quota_id=workshop.quota_id,
        capacity=workshop.capacity,
        remaining=workshop.capacity,
    )
