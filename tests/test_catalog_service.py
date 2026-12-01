"""Verification tests for the untrusted third-party CatalogService and data/products.json.

Run before building agent logic to verify documented signatures, return types,
sync/async parity, edge cases, bugs, and data quirks.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from catalog import CatalogService, ProductNotFound


@pytest.fixture(scope="module")
def svc() -> CatalogService:
    return CatalogService()


def test_all_products_and_categories(svc: CatalogService) -> None:
    products = svc.all_products()
    assert isinstance(products, list)
    assert len(products) == 63

    categories = svc.list_categories()
    assert isinstance(categories, list)
    assert len(categories) == 10
    assert categories == sorted(categories)


def test_get_product_valid_and_missing(svc: CatalogService) -> None:
    p = svc.get_product("P-0001")
    assert p["id"] == "P-0001"
    assert "name" in p and "price" in p

    with pytest.raises(ProductNotFound):
        svc.get_product("NONEXISTENT-9999")


def test_search_sync_and_async_parity(svc: CatalogService) -> None:
    sync_hits = svc.search("hex bolt", limit=5, offset=0)
    async_hits = asyncio.run(svc.search_async("hex bolt", limit=5, offset=0))
    assert sync_hits == async_hits
    assert len(sync_hits) <= 5
    assert any(r["id"] == "P-0001" for r in sync_hits)


def test_search_empty_and_whitespace_query(svc: CatalogService) -> None:
    assert svc.search("") == []
    assert svc.search("   ") == []
    assert svc.search("!!!") == []


def test_bug_search_category_filter_is_ignored(svc: CatalogService) -> None:
    """FINDING: CatalogService.search() filters `rows` by category for logging
    but then calls `self._index.lookup(query)` on the full unfiltered index.
    As a result, `category=...` is silently ignored in both search() and search_async().
    """
    hits = svc.search("hex bolt", category="Electrical")
    assert len(hits) > 0
    assert any(r["category"] != "Electrical" for r in hits)


def test_quirk_legacy_pagination_clamps_out_of_range_offset() -> None:
    """FINDING: page_mode='legacy' clamps offset beyond total results to the last page
    instead of returning an empty list.
    """
    strict_svc = CatalogService(page_mode="strict")
    legacy_svc = CatalogService(page_mode="legacy")

    assert strict_svc.search("bolt", limit=5, offset=1000) == []
    legacy_hits = legacy_svc.search("bolt", limit=5, offset=1000)
    assert len(legacy_hits) > 0


def test_data_quirks_in_products_json(svc: CatalogService) -> None:
    """FINDING: data/products.json contains oversized rows (>2000 chars),
    null prices, null/zero stock, and legacy non-'P-' IDs.
    """
    products = svc.all_products()

    oversized = [r["id"] for r in products if len(json.dumps(r)) > 2000]
    assert "P-0061" in oversized

    null_prices = [r["id"] for r in products if r.get("price") is None]
    assert set(null_prices) == {"P-0053", "0090012"}

    null_stock = [r["id"] for r in products if r.get("stock") is None]
    assert null_stock == ["P-0008"]

    zero_stock = [r["id"] for r in products if r.get("stock") == 0]
    assert "P-0028" in zero_stock

    legacy_ids = [r["id"] for r in products if not r["id"].startswith("P-")]
    assert set(legacy_ids) == {"0090012", "0090013"}
