import pytest
from playwright.sync_api import expect

from tests.pages.catalog import CatalogPage
from tests.validators.ui import read_amount

pytestmark = pytest.mark.regression


@pytest.mark.parametrize("order", ["az", "za", "lohi", "hilo"])
def test_sort_changes_the_order_without_losing_products(catalog: CatalogPage, order: str) -> None:
    expect(catalog.products.first).to_be_visible()
    field = catalog.names if order in {"az", "za"} else catalog.prices
    amounts = order in {"lohi", "hilo"}
    expected = sorted(
        field.all_inner_texts(),
        key=read_amount if amounts else str.casefold,
        reverse=order in {"za", "hilo"},
    )
    assert len(set(expected)) > 1

    catalog.sort_order.select_option(order)

    expect(field).to_have_text(expected)
