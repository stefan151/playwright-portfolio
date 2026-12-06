from http import HTTPStatus

import pytest
from playwright.sync_api import expect

from tests.clients.pretix import PretixClient
from tests.data import Workshop
from tests.pages.catalog import CatalogPage
from tests.validators.api import assert_free_order, assert_quota, validate_orders
from tests.validators.ui import (
    assert_registration_confirmation,
    assert_shop_is_open,
    assert_workshop_is_fully_booked,
)


@pytest.mark.smoke
def test_shop_offers_the_seeded_workshop(catalog: CatalogPage, workshop: Workshop) -> None:
    catalog.open()

    assert_shop_is_open(catalog, workshop)


@pytest.mark.smoke
def test_booking_the_last_two_seats(
    catalog: CatalogPage, pretix: PretixClient, workshop: Workshop
) -> None:
    email = "avery@example.com"
    catalog.open()
    checkout = catalog.start_registration(workshop.product_name, quantity=workshop.capacity)
    checkout.continue_with_email(email)
    expect(checkout.review_heading).to_be_visible()

    confirmation = checkout.confirm()

    code = assert_registration_confirmation(
        confirmation, product_name=workshop.product_name, quantity=workshop.capacity
    )
    order = assert_free_order(
        pretix.order(workshop.slug, code),
        status=HTTPStatus.OK,
        event=workshop.slug,
        email=email,
        product_id=workshop.product_id,
        quantity=workshop.capacity,
    )
    assert order["code"] == code
    assert_quota(
        pretix.quotas(workshop.slug),
        quota_id=workshop.quota_id,
        capacity=workshop.capacity,
        remaining=0,
    )

    assert_workshop_is_fully_booked(catalog, workshop.product_name)


def test_invalid_email_leaves_checkout_open_and_creates_no_order(
    catalog: CatalogPage, pretix: PretixClient, workshop: Workshop
) -> None:
    catalog.open()
    checkout = catalog.start_registration(workshop.product_name, quantity=1)

    checkout.continue_with_email("invalid-email")

    expect(checkout.invalid_email).to_be_focused()
    expect(checkout.review_heading).to_have_count(0)
    assert validate_orders(pretix.orders(workshop.slug))["count"] == 0
