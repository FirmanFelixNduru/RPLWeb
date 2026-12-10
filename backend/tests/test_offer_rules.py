"""
CompareBuy — Tests (#86): canonical marketplaces, live/fallback separation, listing accuracy filters,
price band on fetch and on stored snapshots, and a sanity pass over all 48 catalog products.
"""
import os
import unittest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

from tests import _pretty  # noqa: F401

from app.data.fallback_catalog import ALL_PRODUCTS, get_product_by_id
from app.schemas import MarketplacePrice, MarketplacePriceSource
from app.services import offer_rules, price_providers, price_snapshot, scraper
from tests.test_realtime_prices import _SnapshotCase

NOW = datetime.now(timezone.utc).isoformat()


def offer(marketplace, price, source="serpapi", url="https://www.tokopedia.com/p"):
    return MarketplacePrice(marketplace=marketplace, price=price, url=url, seller=marketplace,
                            source=source, captured_at=None if source == "fallback" else NOW)


def keys(offers):
    return [offer_rules.marketplace_key(o.marketplace) for o in offers]


class TestCanonicalMarketplace(unittest.TestCase):
    def test_aliases_collapse_to_one_name(self):
        cases = {
            "Shopee": ("shopee", "Shopee.Co.Id", "shopee indonesia", "Shopee Mall", "www.shopee.co.id", "Shopee - tokoabc"),
            "Tokopedia": ("Tokopedia.Com", "tokopedia indonesia", "TOKOPEDIA"),
            "Lazada": ("lazada.co.id", "Lazada Indonesia", "LazMall"),
            "Blibli": ("blibli.com", "BliBli"),
            "Bukalapak": ("bukalapak.com",),
            "Eraspace": ("eraspace.com", "Erafone"),
            "iBox": ("ibox", "iBox.co.id"),
            "Digimap": ("digimap.co.id",),
            "Bhinneka": ("bhinneka.com",),
            "Samsung Indonesia": ("samsung", "Samsung.com", "samsung indonesia"),
            "Xiaomi Indonesia": ("mi.co.id", "Xiaomi Indonesia"),
        }
        for canonical, spellings in cases.items():
            for spelling in spellings:
                self.assertEqual(offer_rules.canonical_marketplace(spelling), canonical, spelling)

    def test_unknown_stores_are_normalised_consistently(self):
        self.assertEqual(offer_rules.marketplace_key("tokoxyz.com"), offer_rules.marketplace_key("TokoXYZ"))

    def test_foreign_merchants(self):
        for name in ("eBay", "ebay - seller", "Amazon.com", "AliExpress", "StockX", "Walmart", "Best Buy",
                     "Newegg", "Back Market", "Swappa", "Mercari", "Rakuten", "Etsy", "Target", "Costco", "DHgate"):
            self.assertTrue(offer_rules.is_foreign_merchant(name), name)
        self.assertTrue(offer_rules.is_foreign_merchant("Seller", "https://www.ebay.com/itm/1"))
        self.assertFalse(offer_rules.is_foreign_merchant("Shopee", "https://shopee.co.id/x"))


class TestListingFilters(unittest.TestCase):
    def test_used_and_accessory_titles(self):
        for title in ("Xiaomi 14 Ultra second mulus", "Xiaomi 14 Ultra BEKAS", "Xiaomi 14 Ultra ex-inter",
                      "Xiaomi 14 Ultra photography kit", "Case Xiaomi 14 Ultra", "Tempered glass Xiaomi 14 Ultra",
                      "Xiaomi 14 Ultra unit only", "Charger Xiaomi 14 Ultra"):
            self.assertTrue(offer_rules.has_negative_term(title, "Xiaomi 14 Ultra", "smartphone"), title)
        self.assertFalse(offer_rules.has_negative_term("Xiaomi 14 Ultra 16/512 resmi", "Xiaomi 14 Ultra", "smartphone"))

    def test_terms_that_are_part_of_the_product_are_allowed(self):
        self.assertFalse(offer_rules.has_negative_term(
            "Sony WF-1000XM5 with Wireless Charging Case", "Sony WF-1000XM5", "tws"))
        self.assertFalse(offer_rules.has_negative_term(
            "Apple Watch Series 11 42mm Aluminium Case with Sport Band", "Apple Watch Series 11", "smartwatch"))
        self.assertTrue(offer_rules.has_negative_term("Strap Apple Watch Series 11", "Apple Watch Series 11", "smartwatch"))

    def test_base_configuration_conflicts(self):
        xiaomi = get_product_by_id("sm-004")  # 16 GB / 512 GB
        for title in ("Xiaomi 14 Ultra 16/256", "Xiaomi 14 Ultra 1TB", "Xiaomi 14 Ultra 256 GB"):
            self.assertTrue(offer_rules.configuration_conflicts(title, xiaomi), title)
        for title in ("Xiaomi 14 Ultra 16GB 512GB", "Xiaomi 14 Ultra", "Xiaomi 14 Ultra 16/512"):
            self.assertFalse(offer_rules.configuration_conflicts(title, xiaomi), title)
        watch = get_product_by_id("sw-002")  # 40mm
        self.assertTrue(offer_rules.configuration_conflicts("Samsung Galaxy Watch 7 44mm", watch))
        self.assertFalse(offer_rules.configuration_conflicts("Samsung Galaxy Watch 7 40mm", watch))
        macbook = get_product_by_id("lp-007")  # 13-inch
        self.assertTrue(offer_rules.configuration_conflicts("MacBook Air 15 inch M4", macbook))
        self.assertFalse(offer_rules.configuration_conflicts("MacBook Air 13.6 inch M4", macbook))

    def test_price_band(self):
        self.assertFalse(offer_rules.price_in_band(10_790_000, 14_999_000))  # below 72%
        self.assertTrue(offer_rules.price_in_band(10_800_000, 14_999_000))
        self.assertTrue(offer_rules.price_in_band(20_240_000, 14_999_000))
        self.assertFalse(offer_rules.price_in_band(20_260_000, 14_999_000))  # above 135%


class TestSerpApiAccuracy(unittest.TestCase):
    def test_only_accurate_local_listings_survive_and_aliases_merge(self):
        def item(title, price, source):
            return {"title": title, "price": f"Rp{price}", "source": source, "link": "https://www.example.co.id/p"}

        payload = {"shopping_results": [
            item("Xiaomi 14 Ultra 16/512", 15_500_000, "Shopee"),
            item("Xiaomi 14 Ultra 16/512", 15_000_000, "Shopee.co.id"),
            item("Xiaomi 14 Ultra 512GB", 14_900_000, "Tokopedia.com"),
            item("Xiaomi 14 Ultra 512GB", 14_000_000, "eBay"),
            item("Xiaomi 14 Ultra second", 12_000_000, "Blibli"),
            item("Xiaomi 14 Ultra 256GB", 13_000_000, "Lazada"),
            item("Xiaomi 14 Ultra 512GB", 10_000_000, "Bukalapak"),
            item("Xiaomi 14 Ultra 512GB", 24_970_000, "Bhinneka"),
        ]}
        result = price_providers.parse_serpapi_results(payload, "Xiaomi 14 Ultra", NOW, get_product_by_id("sm-004"))
        self.assertEqual([(o.marketplace, o.price) for o in result],
                         [("Tokopedia", 14_900_000), ("Shopee", 15_000_000)])


class TestResponseSeparation(unittest.TestCase):
    def test_provider_offers_replace_fallback_rows(self):
        response = scraper.build_price_response("sm-004", "Xiaomi 14 Ultra", [
            offer("Tokopedia.com", 15_000_000), offer("Tokopedia", 14_800_000), offer("shopee.co.id", 15_100_000),
        ])
        self.assertEqual([(p.marketplace, p.price) for p in response.prices],
                         [("Tokopedia", 14_800_000), ("Shopee", 15_100_000)])
        self.assertTrue(all(p.source == MarketplacePriceSource.SERPAPI for p in response.prices))

    def test_all_live_offers_rejected_gives_structured_fallback(self):
        response = scraper.build_price_response("sm-004", "Xiaomi 14 Ultra", [offer("eBay", 15_000_000), offer("Shopee", 1_000_000)])
        self.assertTrue(response.prices)
        self.assertTrue(all(p.source == MarketplacePriceSource.FALLBACK for p in response.prices))


class TestAllCatalogProducts(unittest.TestCase):
    def test_48_products_never_empty_and_never_duplicated(self):
        self.assertEqual(len(ALL_PRODUCTS), 48)
        for product in ALL_PRODUCTS:
            fallback = scraper.build_price_response(product.id, product.name, [])
            self.assertTrue(fallback.prices, product.id)
            self.assertEqual(len(keys(fallback.prices)), len(set(keys(fallback.prices))), product.id)
            live = scraper.build_price_response(product.id, product.name, [
                offer("Shopee", product.price), offer("shopee.co.id", product.price),
                offer("Tokopedia.Com", product.price), offer("Tokopedia", product.price),
            ])
            self.assertEqual(sorted(keys(live.prices)), ["shopee", "tokopedia"], product.id)


class TestStoredSnapshotsAreCleanedOnRead(_SnapshotCase):
    async def test_old_rows_are_filtered_and_deduplicated(self):
        self.add_row(1, marketplace="Shopee", price=22_500_000)
        self.add_row(1, marketplace="shopee.co.id", price=22_300_000)
        self.add_row(1, marketplace="eBay", price=22_000_000)
        self.add_row(1, marketplace="Lazada", price=9_000_000, source="scraped")
        self.add_row(1, marketplace="Blibli", price=40_000_000)
        self.add_row(1, marketplace="Tokopedia", price=21_000_000, source="fallback")
        response, stale = await price_snapshot.read_snapshot("sm-008", "Samsung Galaxy S25 Ultra")
        self.assertFalse(stale)
        self.assertEqual([(p.marketplace, p.price) for p in response.prices], [("Shopee", 22_300_000)])

    async def test_only_bad_rows_means_no_snapshot_and_labelled_fallback(self):
        self.add_row(1, marketplace="eBay", price=22_000_000)
        self.add_row(1, marketplace="Shopee", price=5_000_000)
        self.assertIsNone(await price_snapshot.read_snapshot("sm-008", "Samsung Galaxy S25 Ultra"))
        with patch.dict(os.environ, {"ENABLE_LEGACY_HTML_SCRAPER": "false"}):
            response = await price_snapshot.get_prices("sm-008", "Samsung Galaxy S25 Ultra", AsyncMock())
        self.assertTrue(response.prices)
        self.assertTrue(all(p.source == MarketplacePriceSource.FALLBACK for p in response.prices))

    async def test_empty_provider_result_is_not_requeried_immediately(self):
        with patch.dict(os.environ, {"ENABLE_LEGACY_HTML_SCRAPER": "false"}), \
                patch.object(price_snapshot, "refresh", AsyncMock(return_value=None)) as refresh:
            for _ in range(2):
                await price_snapshot.get_prices("sm-008", "Samsung Galaxy S25 Ultra", AsyncMock())
        self.assertEqual(refresh.await_count, 1)


if __name__ == "__main__":
    unittest.main()
