import os
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from pathlib import Path
from uuid import uuid4

import pytest
from playwright.sync_api import Page, Playwright

from tests.clients.pretix import PretixClient
from tests.data import Workshop
from tests.pages.catalog import CatalogPage
from tests.validators.api import assert_status, read_json, validate_orders


ORGANIZER = "playwright-portfolio"
TOKEN_FILE = Path(__file__).resolve().parents[1] / ".pretix-token"


@pytest.fixture(scope="session")
def pretix_url() -> str:
    return os.environ.get("PRETIX_BASE_URL", "http://127.0.0.1:8345").rstrip("/")


@pytest.fixture(scope="session")
def pretix_token() -> str:
    token = os.environ.get("PRETIX_API_TOKEN", "").strip()
    if not token and TOKEN_FILE.is_file():
        token = TOKEN_FILE.read_text(encoding="ascii").strip()
    if not token:
        raise pytest.UsageError("Run python infra/seed.py or set PRETIX_API_TOKEN.")
    return token


@pytest.fixture
def pretix(playwright: Playwright, pretix_url: str, pretix_token: str) -> Iterator[PretixClient]:
    context = playwright.request.new_context(
        base_url=pretix_url,
        extra_http_headers={"Authorization": f"Token {pretix_token}", "Accept-Language": "en"},
        timeout=10000,
    )
    try:
        yield PretixClient(context, ORGANIZER)
    finally:
        context.dispose()


@pytest.fixture
def workshop(pretix: PretixClient, pretix_url: str) -> Iterator[Workshop]:
    """Give each test a shop with two seats of its own."""
    slug = f"workshop-{uuid4().hex[:12]}"
    title = "Fieldnote Printmaking Workshop"
    product_name = "Workshop admission"
    quota_name = "Workshop seats"
    capacity = 2
    event_date = (datetime.now(UTC) + timedelta(days=30)).replace(microsecond=0)

    response = pretix.create_event(
        {
            "slug": slug,
            "name": {"en": title},
            "date_from": event_date.isoformat(),
            "currency": "EUR",
            "timezone": "UTC",
            "testmode": True,
            "is_public": False,
        }
    )
    assert_status(response, HTTPStatus.CREATED)

    try:
        settings = pretix.update_settings(
            slug,
            {
                "locale": "en",
                "locales": ["en"],
                "cookie_consent": False,
                "redirect_to_checkout_directly": True,
                "attendee_names_asked": False,
                "order_email_asked_twice": False,
                "hide_sold_out": False,
            },
        )
        assert_status(settings, HTTPStatus.OK)

        product = read_json(
            pretix.create_product(
                slug, {"name": {"en": product_name}, "default_price": "0.00", "admission": True}
            ),
            HTTPStatus.CREATED,
        )
        quota = read_json(
            pretix.create_quota(slug, {"name": quota_name, "size": capacity, "items": [product["id"]]}),
            HTTPStatus.CREATED,
        )
        # The shop needs to be live for checkout. Test mode is a separate setting.
        published = read_json(pretix.update_event(slug, {"live": True}), HTTPStatus.OK)
        assert published["live"] and published["testmode"] and not published["is_public"]

        yield Workshop(
            slug=slug,
            title=title,
            shop_url=f"{pretix_url}/{ORGANIZER}/{slug}/",
            product_name=product_name,
            product_id=product["id"],
            quota_id=quota["id"],
            quota_name=quota_name,
            capacity=capacity,
        )
    finally:
        # pretix only lets us delete the event once its test orders are gone.
        orders = validate_orders(pretix.orders(slug))
        assert orders["count"] == len(orders["results"]), "Unexpected pagination in a test event."
        for order in orders["results"]:
            assert order["event"] == slug and order["testmode"]
            assert_status(pretix.delete_order(slug, order["code"]), HTTPStatus.NO_CONTENT)
        assert_status(pretix.delete_event(slug), HTTPStatus.NO_CONTENT)


@pytest.fixture
def catalog(page: Page, workshop: Workshop) -> CatalogPage:
    return CatalogPage(page, workshop.shop_url)
