"""
CompareBuy — Tests: real-time price providers (SerpAPI, brand JSON-LD) and the PostgreSQL SWR snapshot layer.

No network: HTTP is mocked with httpx.MockTransport; the database is in-memory SQLite.
"""
import json
import logging
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from tests import _pretty  # noqa: F401

import httpx
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.db import Base
from app.entities import Brand, Marketplace, MarketplacePrice as PriceEntity, Product
from app.repositories import price_repo
from app.schemas import MarketplacePrice, MarketplacePriceSource, PriceResponse
from app.services import price_providers as pp
from app.services import price_snapshot as snap

NOW = datetime.now(timezone.utc).isoformat()


def serp_item(title, price, source="Tokopedia", link="https://www.tokopedia.com/x"):
    return {"title": title, "price": price, "source": source, "link": link}


class TestTitleMatch(unittest.TestCase):
    def test_matches_and_rejects_variants(self):
        self.assertTrue(pp.title_matches_product("Samsung Galaxy S25 Ultra", "Samsung Galaxy S25 Ultra 12/256GB"))
        self.assertFalse(pp.title_matches_product("Samsung Galaxy S25", "Samsung Galaxy S25 Ultra 12/256GB"))
        self.assertFalse(pp.title_matches_product("Samsung Galaxy S25 Ultra", "Samsung Galaxy S24 Ultra"))
        self.assertFalse(pp.title_matches_product("", "x"))


class TestSerpApiParsing(unittest.TestCase):
    NAME = "Samsung Galaxy S25 Ultra"

    def parse(self, items):
        return pp.parse_serpapi_results({"shopping_results": items}, self.NAME, NOW)

    def test_cheapest_per_merchant_sorted_and_labelled(self):
        offers = self.parse([
            serp_item("Samsung Galaxy S25 Ultra 256GB", "Rp 23.500.000", "Tokopedia"),
            serp_item("Samsung Galaxy S25 Ultra 512GB", "Rp 22.900.000", "Tokopedia"),
            serp_item("Samsung Galaxy S25 Ultra", "Rp 23.100.000", "Blibli", "https://www.blibli.com/p"),
        ])
        self.assertEqual([(o.marketplace, o.price) for o in offers], [("Tokopedia", 22900000), ("Blibli", 23100000)])
        self.assertTrue(all(o.source == MarketplacePriceSource.SERPAPI for o in offers))

    def test_rejects_accessories_installments_wrong_variant_and_unsafe_links(self):
        offers = self.parse([
            serp_item("Casing Samsung Galaxy S25 Ultra", "Rp 150.000"),
            serp_item("Samsung Galaxy S25 Ultra", "Rp 1.900.000/bln"),
            serp_item("Samsung Galaxy S25 Ultra Plus", "Rp 20.000.000"),
            serp_item("Samsung Galaxy S25 Ultra", "Rp 22.000.000", "Shopee", "http://shopee.co.id/x"),
            serp_item("Samsung Galaxy S25 Ultra", "Rp 22.000.000", "", "https://a.example/x"),
            serp_item("Samsung Galaxy S25 Ultra", "gratis", "Lazada", "https://www.lazada.co.id/x"),
            "bukan dict", None,
        ])
        self.assertEqual(offers, [])

    def test_bad_payloads_are_empty(self):
        for payload in (None, [], {}, {"shopping_results": None}, {"shopping_results": "x"}):
            self.assertEqual(pp.parse_serpapi_results(payload, self.NAME, NOW), [])

    def test_caps_offers_per_product(self):
        items = [serp_item("Samsung Galaxy S25 Ultra", f"Rp {20 + i}.000.000", f"Toko{i}", f"https://t{i}.example/x")
                 for i in range(9)]
        self.assertEqual(len(self.parse(items)), pp.MAX_OFFERS_PER_PRODUCT)


class TestSerpApiFetch(unittest.IsolatedAsyncioTestCase):
    NAME = "Samsung Galaxy S25 Ultra"

    def client(self, handler):
        return httpx.AsyncClient(transport=httpx.MockTransport(handler))

    async def test_without_key_makes_no_request(self):
        calls = []
        with patch.dict(os.environ, {"SERPAPI_API_KEY": ""}):
            result = await pp.fetch_serpapi_offers(self.NAME, client=self.client(lambda r: calls.append(r)))
        self.assertEqual(result, [])
        self.assertEqual(calls, [])

    async def test_request_params_and_parsing(self):
        seen = {}

        def handler(request):
            seen.update(dict(request.url.params))
            return httpx.Response(200, json={"shopping_results": [serp_item("Samsung Galaxy S25 Ultra", "Rp 22.999.000")]})

        with patch.dict(os.environ, {"SERPAPI_API_KEY": "test-key"}):
            result = await pp.fetch_serpapi_offers(self.NAME, client=self.client(handler))
        self.assertEqual({k: seen[k] for k in ("engine", "gl", "hl", "currency", "q")},
                         {"engine": "google_shopping", "gl": "id", "hl": "id", "currency": "IDR", "q": self.NAME})
        self.assertEqual([o.price for o in result], [22999000])

    async def test_http_errors_and_exceptions_return_empty_without_leaking_the_key(self):
        def boom(request):
            raise httpx.ConnectError("failed for " + str(request.url))

        with patch.dict(os.environ, {"SERPAPI_API_KEY": "SECRET-KEY-123"}):
            for handler in (lambda r: httpx.Response(429), lambda r: httpx.Response(200, text="not json"), boom):
                with self.assertLogs("app.services.price_providers", level=logging.WARNING) as logs:
                    self.assertEqual(await pp.fetch_serpapi_offers(self.NAME, client=self.client(handler)), [])
                self.assertNotIn("SECRET-KEY-123", "\n".join(logs.output))

    def test_budget_parsing(self):
        with patch.dict(os.environ, {"SERPAPI_MONTHLY_BUDGET": "abc"}):
            self.assertEqual(pp.get_serpapi_monthly_budget(), 220)
        with patch.dict(os.environ, {"SERPAPI_MONTHLY_BUDGET": "-5"}):
            self.assertEqual(pp.get_serpapi_monthly_budget(), 220)
        with patch.dict(os.environ, {"SERPAPI_MONTHLY_BUDGET": "10"}):
            self.assertEqual(pp.get_serpapi_monthly_budget(), 10)


def jsonld_page(items):
    data = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [{"@type": "ListItem", "item": i} for i in items]}
    return f'<html><script type="application/ld+json">{json.dumps(data)}</script><script type="application/ld+json">{{bad json</script></html>'


def product_ld(name, price, url, availability="https://schema.org/InStock", currency="IDR"):
    return {"@type": "Product", "@id": url, "name": name,
            "offers": {"@type": "Offer", "priceCurrency": currency, "price": str(price), "availability": availability}}


class TestBrandJsonLd(unittest.IsolatedAsyncioTestCase):
    S25 = "https://www.samsung.com/id/smartphones/galaxy-s25-ultra/buy/?modelCode=SM-S938"

    def setUp(self):
        pp._brand_listing_cache.clear()

    def test_parse_only_idr_https_samsung_products(self):
        html = jsonld_page([
            product_ld("Galaxy S25 Ultra", 22999000, self.S25),
            product_ld("Galaxy X", 100, self.S25),
            product_ld("Galaxy Y", 5000000, self.S25, currency="USD"),
            product_ld("Galaxy Z", 5000000, "https://evil.example/galaxy-z"),
            product_ld("Galaxy W", 5000000, "http://www.samsung.com/id/w"),
            product_ld("Galaxy V", "abc", self.S25),
        ])
        items = pp.parse_brand_jsonld(html, "samsung")
        self.assertEqual([i["name"] for i in items], ["Galaxy S25 Ultra"])
        self.assertTrue(items[0]["available"])

    def test_match_exact_name_cheapest_available_skips_exclusive_variants(self):
        items = [
            {"name": "Galaxy S25 Ultra", "price": 23500000, "url": self.S25, "available": True},
            {"name": "Galaxy S25 Ultra", "price": 22999000, "url": self.S25, "available": True},
            {"name": "Galaxy S25 Ultra (Samsung.com only)", "price": 21000000, "url": self.S25, "available": True},
            {"name": "Galaxy S25", "price": 15000000, "url": self.S25, "available": True},
            {"name": "Galaxy S25 Ultra", "price": 20000000, "url": self.S25, "available": False},
        ]
        offer = pp.match_brand_offer(items, "samsung", "Samsung Galaxy S25 Ultra", NOW)
        self.assertEqual(offer.price, 22999000)
        self.assertEqual(offer.source, MarketplacePriceSource.BRAND_JSONLD)
        self.assertIsNone(pp.match_brand_offer(items, "samsung", "Samsung Galaxy S24 Ultra", NOW))
        self.assertIsNone(pp.match_brand_offer([], "samsung", "Samsung Galaxy S25 Ultra", NOW))

    async def test_fetch_uses_listing_once_and_caches(self):
        calls = []

        def handler(request):
            calls.append(str(request.url))
            return httpx.Response(200, text=jsonld_page([product_ld("Galaxy S25 Ultra", 22999000, self.S25)]))

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        first = await pp.fetch_brand_offers("Samsung", "Samsung Galaxy S25 Ultra", client=client)
        second = await pp.fetch_brand_offers("samsung", "Samsung Galaxy S25 Ultra", client=client)
        self.assertEqual((len(first), len(second)), (1, 1))
        self.assertEqual(len(calls), len(pp.BRAND_LISTINGS["samsung"]))  # each listing once, then cached
        self.assertTrue(calls[0].startswith("https://www.samsung.com/id/"))

    async def test_unsupported_brand_and_failures_are_empty(self):
        client = httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(503)))
        self.assertEqual(await pp.fetch_brand_offers("Apple", "Apple iPhone 15", client=client), [])
        self.assertEqual(await pp.fetch_brand_offers("Samsung", "Samsung Galaxy S25 Ultra", client=client), [])

        def boom(request):
            raise httpx.ConnectTimeout("t")

        client = httpx.AsyncClient(transport=httpx.MockTransport(boom))
        self.assertEqual(await pp.fetch_brand_offers("Samsung", "Samsung Galaxy S25 Ultra", client=client), [])


class _SnapshotCase(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

        @event.listens_for(self.engine, "connect")
        def _fk(dbapi_conn, _):
            dbapi_conn.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        with self.Session() as db:
            brand = Brand(name="Samsung")
            db.add(brand)
            db.flush()
            db.add(Product(id="sm-008", name="Samsung Galaxy S25 Ultra", brand_id=brand.id, category="smartphone", price=22999000))
            db.commit()
        self.patches = [
            patch.object(price_repo, "SessionLocal", self.Session),
            patch.dict(os.environ, {"APP_ENV": "development", "SERPAPI_API_KEY": "", "PRICE_SNAPSHOT_TTL_HOURS": "", "SERPAPI_MONTHLY_BUDGET": "", "ENABLE_LEGACY_HTML_SCRAPER": "true"}),
            # Tests must never reach the network; individual tests override these.
            patch.object(pp, "fetch_brand_offers", AsyncMock(return_value=[])),
            patch.object(pp, "fetch_serpapi_offers", AsyncMock(return_value=[])),
        ]
        for p in self.patches:
            p.start()
        snap._serpapi_calls_in_process = 0
        snap._refreshing.clear()
        snap._empty_until.clear()
        pp._brand_listing_cache.clear()

    async def asyncTearDown(self):
        await snap.aclose()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.engine.dispose()

    def add_row(self, hours_ago, source="serpapi", marketplace="Tokopedia", price=22000000):
        captured = datetime.now(timezone.utc) - timedelta(hours=hours_ago)
        with self.Session() as db:
            mkt = db.query(Marketplace).filter_by(code=marketplace.lower()).first()
            if mkt is None:
                mkt = Marketplace(code=marketplace.lower(), name=marketplace)
                db.add(mkt)
                db.flush()
            db.add(PriceEntity(product_id="sm-008", marketplace_id=mkt.id, price=price, seller=marketplace,
                               url="https://www.tokopedia.com/x", available=True, source=source, captured_at=captured))
            db.commit()

    async def legacy_ok(self, pid, name):
        self.legacy_calls += 1
        return PriceResponse(product_id=pid, product_name=name, prices=[], last_updated="legacy")

    legacy_calls = 0


class TestSnapshotSwr(_SnapshotCase):
    async def test_fresh_snapshot_is_served_without_legacy_or_providers(self):
        self.add_row(hours_ago=2)
        with patch.object(snap, "refresh", AsyncMock()) as refresh:
            result = await snap.get_prices("sm-008", "Samsung Galaxy S25 Ultra", self.legacy_ok)
        self.assertEqual(self.legacy_calls, 0)
        refresh.assert_not_called()
        self.assertEqual(result.prices[0].price, 22000000)
        self.assertEqual(result.prices[0].source, MarketplacePriceSource.SERPAPI)
        self.assertNotIn("data lama", result.last_updated)

    async def test_fallback_rows_do_not_count_as_live_snapshots(self):
        self.add_row(hours_ago=1, source="fallback")
        self.assertIsNone(await snap.read_snapshot("sm-008", "Samsung Galaxy S25 Ultra"))
        result = await snap.get_prices("sm-008", "Samsung Galaxy S25 Ultra", self.legacy_ok)
        self.assertEqual((self.legacy_calls, result.last_updated), (1, "legacy"))

    async def test_stale_snapshot_is_returned_and_one_background_refresh_runs(self):
        self.add_row(hours_ago=24 * 8)
        started = []

        async def fake_refresh(pid, name):
            started.append(pid)

        with patch.dict(os.environ, {"SERPAPI_API_KEY": "k"}), patch.object(snap, "refresh", fake_refresh):
            first = await snap.get_prices("sm-008", "Samsung Galaxy S25 Ultra", self.legacy_ok)
            second = await snap.get_prices("sm-008", "Samsung Galaxy S25 Ultra", self.legacy_ok)
            await snap.aclose()
        self.assertIn("data lama", first.last_updated)
        self.assertEqual(second.prices[0].price, 22000000)
        self.assertEqual(self.legacy_calls, 0)
        self.assertLessEqual(len(started), 2)
        self.assertGreaterEqual(len(started), 1)

    async def test_ttl_env_controls_staleness(self):
        self.add_row(hours_ago=5)
        with patch.dict(os.environ, {"PRICE_SNAPSHOT_TTL_HOURS": "1", "SERPAPI_API_KEY": ""}):
            result = await snap.get_prices("sm-008", "Galaxy Tak Dikenal Xyz", self.legacy_ok)
            # no provider for an unknown brand and no key: stale snapshot -> legacy refresh path
            self.assertEqual(self.legacy_calls, 1)
        self.assertEqual(result.last_updated, "legacy")
        for bad in ("abc", "0", "-3"):
            with patch.dict(os.environ, {"PRICE_SNAPSHOT_TTL_HOURS": bad}):
                self.assertEqual(snap.get_snapshot_ttl_hours(), 168)
        with patch.dict(os.environ, {"PRICE_SNAPSHOT_TTL_HOURS": "24"}):
            self.assertEqual(snap.get_snapshot_ttl_hours(), 24.0)

    async def test_stale_snapshot_survives_legacy_failure(self):
        self.add_row(hours_ago=24 * 9)

        async def failing(pid, name):
            raise RuntimeError("scrape down")

        result = await snap.get_prices("sm-008", "Galaxy Tak Dikenal Xyz", failing)
        self.assertEqual(result.prices[0].price, 22000000)

    async def test_no_snapshot_no_provider_uses_legacy(self):
        result = await snap.get_prices("sm-008", "Galaxy Tak Dikenal Xyz", self.legacy_ok)
        self.assertEqual((self.legacy_calls, result.last_updated), (1, "legacy"))

    async def test_no_snapshot_with_providers_refreshes_persists_then_serves_from_db(self):
        offer = MarketplacePrice(marketplace="Blibli", price=22500000, url="https://www.blibli.com/p", seller="Blibli",
                                 available=True, source=MarketplacePriceSource.SERPAPI, captured_at=NOW)
        with patch.dict(os.environ, {"SERPAPI_API_KEY": "k"}), \
             patch.object(pp, "fetch_serpapi_offers", AsyncMock(return_value=[offer])), \
             patch.object(pp, "fetch_brand_offers", AsyncMock(return_value=[])):
            first = await snap.get_prices("sm-008", "Samsung Galaxy S25 Ultra", self.legacy_ok)
            second = await snap.get_prices("sm-008", "Samsung Galaxy S25 Ultra", self.legacy_ok)
        self.assertEqual(self.legacy_calls, 0)
        self.assertEqual(first.prices[0].price, 22500000)
        self.assertEqual(second.prices[0].price, 22500000)
        with self.Session() as db:
            rows = db.query(PriceEntity).all()
            self.assertEqual([(r.source, r.price) for r in rows], [("serpapi", 22500000)])

    async def test_providers_returning_nothing_fall_back_to_legacy(self):
        with patch.dict(os.environ, {"SERPAPI_API_KEY": "k"}), \
             patch.object(pp, "fetch_serpapi_offers", AsyncMock(return_value=[])), \
             patch.object(pp, "fetch_brand_offers", AsyncMock(return_value=[])):
            result = await snap.get_prices("sm-008", "Samsung Galaxy S25 Ultra", self.legacy_ok)
        self.assertEqual(result.last_updated, "legacy")

    async def test_budget_blocks_serpapi_but_not_brand(self):
        brand_offer = MarketplacePrice(marketplace="Samsung Indonesia", price=22999000, url="https://www.samsung.com/id/x",
                                       seller="Samsung", available=True, source=MarketplacePriceSource.BRAND_JSONLD, captured_at=NOW)
        serp = AsyncMock(return_value=[])
        with patch.dict(os.environ, {"SERPAPI_API_KEY": "k", "SERPAPI_MONTHLY_BUDGET": "0"}), \
             patch.object(pp, "fetch_serpapi_offers", serp), \
             patch.object(pp, "fetch_brand_offers", AsyncMock(return_value=[brand_offer])):
            result = await snap.refresh("sm-008", "Samsung Galaxy S25 Ultra")
        serp.assert_not_called()
        self.assertEqual(result.prices[0].source, MarketplacePriceSource.BRAND_JSONLD)

    async def test_budget_uses_db_count_for_this_month(self):
        self.add_row(hours_ago=1, source="serpapi")
        with patch.dict(os.environ, {"SERPAPI_API_KEY": "k", "SERPAPI_MONTHLY_BUDGET": "1"}):
            self.assertFalse(await snap.serpapi_budget_left())
        with patch.dict(os.environ, {"SERPAPI_API_KEY": "k", "SERPAPI_MONTHLY_BUDGET": "2"}):
            self.assertTrue(await snap.serpapi_budget_left())
        with patch.dict(os.environ, {"SERPAPI_API_KEY": ""}):
            self.assertFalse(await snap.serpapi_budget_left())

    async def test_unavailable_database_means_no_snapshot(self):
        with patch.object(price_repo, "SessionLocal", None):
            self.assertIsNone(await snap.read_snapshot("sm-008", "Samsung Galaxy S25 Ultra"))
            self.assertEqual(price_repo.count_serpapi_calls_since(datetime.now(timezone.utc)), 0)


class TestDbConstraintsForNewSources(_SnapshotCase):
    def test_new_sources_accepted_and_unknown_rejected(self):
        from sqlalchemy.exc import IntegrityError
        self.add_row(1, source="brand_jsonld", marketplace="Samsung Indonesia")
        with self.assertRaises(IntegrityError):
            self.add_row(1, source="mystery", marketplace="X")


class TestProvidersDisabledInTestEnv(unittest.TestCase):
    def test_no_live_providers_when_app_env_is_test(self):
        with patch.dict(os.environ, {"APP_ENV": "test", "SERPAPI_API_KEY": "k"}):
            self.assertFalse(snap.providers_available("Samsung Galaxy S25 Ultra"))
        with patch.dict(os.environ, {"APP_ENV": "development", "SERPAPI_API_KEY": ""}):
            self.assertTrue(snap.providers_available("Samsung Galaxy S25 Ultra"))
            self.assertFalse(snap.providers_available("Apple iPhone 15"))
        with patch.dict(os.environ, {"APP_ENV": "development", "SERPAPI_API_KEY": "k"}):
            self.assertTrue(snap.providers_available("Apple iPhone 15"))




class TestLegacyScraperOff(_SnapshotCase):
    """#83: without ENABLE_LEGACY_HTML_SCRAPER the slow HTML scrape is skipped and the reference offers are instant."""

    def setUp(self):
        super().setUp()
        self.env = patch.dict(os.environ, {"ENABLE_LEGACY_HTML_SCRAPER": "false"})
        self.env.start()
        self.legacy = AsyncMock(side_effect=AssertionError("legacy scraper must not run"))

    def tearDown(self):
        self.env.stop()
        super().tearDown()

    def test_flag_defaults(self):
        with patch.dict(os.environ, {"ENABLE_LEGACY_HTML_SCRAPER": "", "APP_ENV": "production"}):
            self.assertFalse(snap.legacy_scraper_enabled())
        with patch.dict(os.environ, {"ENABLE_LEGACY_HTML_SCRAPER": "", "APP_ENV": "test"}):
            self.assertTrue(snap.legacy_scraper_enabled())
        with patch.dict(os.environ, {"ENABLE_LEGACY_HTML_SCRAPER": "TRUE", "APP_ENV": "production"}):
            self.assertTrue(snap.legacy_scraper_enabled())

    async def test_new_catalog_product_gets_labelled_reference_offers_not_empty(self):
        result = await snap.get_prices("lp-007", "Some Laptop", self.legacy)
        self.legacy.assert_not_called()
        self.assertEqual({p.marketplace for p in result.prices}, {"Tokopedia", "Shopee", "Lazada"})
        self.assertTrue(all(p.source == MarketplacePriceSource.FALLBACK and p.captured_at is None for p in result.prices))
        self.assertTrue(all(scraper_valid(str(p.url)) for p in result.prices))
        self.assertIn("fallback", result.last_updated.lower())

    async def test_unknown_product_stays_empty(self):
        result = await snap.get_prices("zz-999", "Nope", self.legacy)
        self.assertEqual(result.prices, [])

    async def test_stale_snapshot_without_provider_is_served_without_scraping(self):
        self.add_row(hours_ago=24 * 9)
        result = await snap.get_prices("sm-008", "Galaxy Tak Dikenal Xyz", self.legacy)
        self.legacy.assert_not_called()
        self.assertEqual(result.prices[0].price, 22000000)

    async def test_prewarm_is_idempotent_and_survives_failures(self):
        offer = MarketplacePrice(
            marketplace="Samsung Indonesia", price=22999000, url="https://www.samsung.com/id/smartphones/galaxy-s25-ultra/",
            seller="Samsung Indonesia (resmi)", source=MarketplacePriceSource.BRAND_JSONLD,
            captured_at=datetime.now(timezone.utc).isoformat(),
        )
        with patch.object(pp, "fetch_brand_offers", AsyncMock(return_value=[offer])):
            first = await snap.prewarm([("sm-008", "Samsung Galaxy S25 Ultra")])
            second = await snap.prewarm([("sm-008", "Samsung Galaxy S25 Ultra")])
            forced = await snap.prewarm([("sm-008", "Samsung Galaxy S25 Ultra")], force=True)
        self.assertEqual((first["refreshed"], second["fresh"], forced["refreshed"]), (1, 1, 1))
        with patch.object(pp, "fetch_brand_offers", AsyncMock(side_effect=RuntimeError("boom"))):
            failed = await snap.prewarm([("sm-008", "Samsung Galaxy S25 Ultra")], force=True)
        self.assertEqual(failed["failed"], 1)
        none = await snap.prewarm([("sm-008", "Galaxy Tak Dikenal Xyz")], force=True)
        self.assertEqual(none["no_offers"], 1)


def scraper_valid(url):
    from app.services import scraper
    return scraper.is_valid_marketplace_url(url)


class TestBrandListingsExtended(unittest.TestCase):
    ITEMS = [
        {"name": "Galaxy Tab S10 FE (Wi-Fi)", "price": 9999000, "url": "https://www.samsung.com/id/a", "available": True},
        {"name": "Galaxy Tab S10 FE 5G", "price": 11499000, "url": "https://www.samsung.com/id/b", "available": True},
        {"name": "Galaxy Tab S10 FE+ (Wi-Fi)", "price": 14499000, "url": "https://www.samsung.com/id/c", "available": True},
        {"name": "Galaxy Watch8 (Bluetooth, 44 mm)", "price": 5999000, "url": "https://www.samsung.com/id/d", "available": True},
        {"name": "Galaxy Watch8 (Bluetooth, 40 mm)", "price": 5499000, "url": "https://www.samsung.com/id/e", "available": True},
        {"name": "Galaxy Watch8 Classic (Bluetooth, 46 mm)", "price": 6999000, "url": "https://www.samsung.com/id/f", "available": True},
        {"name": "Galaxy Z Fold8 (Samsung.com only)", "price": 28499000, "url": "https://www.samsung.com/id/g", "available": True},
        {"name": "Galaxy Z Fold8", "price": 32499000, "url": "https://www.samsung.com/id/h", "available": True},
    ]

    def price(self, name):
        offer = pp.match_brand_offer(self.ITEMS, "samsung", name, "2026-12-09T00:00:00+00:00")
        return offer.price if offer else None

    def test_variant_listings_match_without_crossing_models(self):
        self.assertEqual(self.price("Samsung Galaxy Tab S10 FE"), 9999000)  # not the 5G or FE+ model
        self.assertEqual(self.price("Samsung Galaxy Watch 8"), 5499000)  # cheapest size, not Classic
        self.assertEqual(self.price("Samsung Galaxy Z Fold8"), 32499000)  # "(Samsung.com only)" is skipped
        self.assertIsNone(self.price("Samsung Galaxy Tab S9 FE"))

    def test_catalog_listings_cover_phones_tablets_watches_and_audio(self):
        joined = " ".join(pp.BRAND_LISTINGS["samsung"])
        for part in ("smartphones", "tablets", "watches", "audio-sound"):
            self.assertIn(part, joined)


class TestPrewarmScript(unittest.TestCase):
    def test_exits_zero_without_database(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
        import sync_realtime_prices
        from app.core import db as core_db
        with patch.object(core_db, "SessionLocal", None):
            self.assertEqual(sync_realtime_prices.main([]), 0)


if __name__ == "__main__":
    unittest.main()
