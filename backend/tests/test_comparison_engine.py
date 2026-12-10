"""
CompareBuy — Tests (#89): atomic comparison engine over all 48 catalog products and the additive
/api/compare fields.
"""
import itertools
import unittest

from fastapi.testclient import TestClient

from tests import _pretty  # noqa: F401

from app.data.fallback_catalog import ALL_PRODUCTS, get_product_by_id
from app.main import app
from app.services import comparison_engine as engine


def rows(*ids, same=True):
    products = [get_product_by_id(i) for i in ids]
    category = products[0].category.value if same else None
    return {r.key: r for s in engine.build_spec_sections(products, category) for r in s.rows}


class TestAllProducts(unittest.TestCase):
    def test_every_same_category_pair_builds_consistently(self):
        self.assertEqual(len(ALL_PRODUCTS), 48)
        pairs = [(a, b) for a, b in itertools.combinations(ALL_PRODUCTS, 2) if a.category == b.category]
        for first, second in pairs:
            products = [first, second]
            category = first.category.value
            sections = engine.build_spec_sections(products, category)
            self.assertTrue(sections, (first.id, second.id))
            for section in sections:
                self.assertEqual(section.diff_count, sum(r.is_different for r in section.rows))
                for row in section.rows:
                    self.assertEqual(set(row.cells), {first.id, second.id})
                    self.assertEqual(row.status == "winner", bool(row.winner_ids), (row.key, first.id, second.id))
                    self.assertEqual(row.is_different, row.status not in ("tie", "same"))
                    if row.status == "winner":  # never a winner against missing data
                        self.assertNotIn(engine.MISSING, [c.display_value for c in row.cells.values()], row.key)
            sectors = engine.build_sector_comparison(products, category, list(engine.SECTOR_LABELS))
            for advantage in engine.build_key_differences(products, sections, sectors):
                self.assertLessEqual(len(advantage.advantages), 5)


class TestEquivalence(unittest.TestCase):
    def test_xiaomi_vs_s24_ultra(self):
        table = rows("sm-004", "sm-001")
        for key in ("soc", "gpu", "os_base"):
            self.assertEqual(table[key].status, "same", key)
        for key in ("refresh_rate_hz", "battery_mah", "water_resistance_tier", "wifi_tier"):
            self.assertEqual(table[key].status, "tie", key)
        self.assertEqual(table["gpu"].cells["sm-001"].sub_label, "1 GHz")
        self.assertEqual(table["wired_charging_w"].cells["sm-004"].delta_text, "+45W")
        self.assertEqual(table["wireless_charging_w"].cells["sm-004"].delta_text, "+65W")
        self.assertEqual(table["rear_camera_count"].winner_ids, ["sm-001"])
        self.assertEqual(table["camera_setup"].status, "info")
        self.assertEqual(table["weight_g"].cells["sm-004"].delta_text, "Lebih ringan 5g")

    def test_for_galaxy_chip_is_a_different_variant(self):
        self.assertEqual(rows("sm-008", "sm-010")["soc"].status, "info")
        self.assertTrue(rows("sm-008", "sm-010")["soc"].is_different)

    def test_secondary_details_do_not_break_equality(self):
        self.assertEqual(rows("lp-003", "lp-004")["gpu"].status, "same")
        self.assertEqual(rows("sw-002", "sw-005")["soc"].status, "same")
        self.assertEqual(rows("tw-001", "tw-005")["water_resistance_tier"].status, "tie")


class TestFalseWinnersFixed(unittest.TestCase):
    def test_smartwatch_days_pixels_and_charging(self):
        table = rows("sw-001", "sw-003")
        self.assertEqual(table["battery_life_hours"].winner_ids, ["sw-003"])  # 14 days beats 36 hours
        self.assertEqual(table["resolution_px"].winner_ids, ["sw-003"])  # 466x466 beats 502x410
        self.assertEqual(table["charging_method"].status, "info")
        self.assertEqual(table["case_size_mm"].status, "info")

    def test_tws_codec_and_driver_numbers_are_not_mined(self):
        table = rows("tw-001", "tw-005")
        self.assertEqual(table["audio_codecs"].status, "info")
        self.assertEqual(table["driver_size_mm"].status, "info")

    def test_tablet_wh_equality(self):
        row = rows("tb-001", "tb-003")["battery_capacity"]
        self.assertEqual(row.status, "tie")
        self.assertEqual({c.display_value for c in row.cells.values()}, {"28.93 Wh"})

    def test_water_resistance_scale(self):
        tier = engine.water_resistance_tier
        order = ["IP69", "IP68", "IP67", "IP57", "IPX5", "IP64", "IP54", "IPX4"]
        values = [tier(v, "smartphone") for v in order]
        self.assertEqual(values, sorted(values, reverse=True))
        self.assertGreater(tier("IP68 & IP69", "smartphone"), tier("IP68", "smartphone"))
        watch = ["WR100 + EN13319", "5ATM + IP68 + MIL-STD-810H", "5ATM + IP69", "WR50 + IP6X", "5ATM"]
        values = [tier(v, "smartwatch") for v in watch]
        self.assertEqual(values, sorted(values, reverse=True))

    def test_laptop_screen_size_never_wins(self):
        self.assertEqual(rows("lp-004", "lp-002")["screen_size_inch"].status, "info")


class TestCompareApi(unittest.TestCase):
    client = TestClient(app)

    def compare(self, *ids):
        response = self.client.post("/api/compare", json={"product_ids": list(ids)})
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_additive_fields_keep_old_contract(self):
        data = self.compare("sm-004", "sm-001")
        for key in ("products", "highlights", "is_same_category", "category", "win_summary", "tied_sectors_summary"):
            self.assertIn(key, data)
        self.assertTrue(data["spec_sections"])
        self.assertEqual(len(data["sector_comparison"]), 8)
        self.assertEqual([k["product_id"] for k in data["key_differences"]], ["sm-004", "sm-001"])
        for item in data["key_differences"]:
            self.assertTrue(3 <= len(item["advantages"]) <= 5)
            self.assertNotIn("price", {a["spec_key"] for a in item["advantages"]})

    def test_cross_category_has_no_winners_or_key_differences(self):
        data = self.compare("sm-001", "lp-001")
        self.assertEqual(data["key_differences"], [])
        self.assertFalse(any(r["winner_ids"] for s in data["spec_sections"] for r in s["rows"]))
        self.assertFalse(any(r["winner_ids"] for r in data["sector_comparison"]))


if __name__ == "__main__":
    unittest.main()
