"""
CompareBuy — Catalog search input handling (P13: #52, #53, #54).
Berjalan lokal tanpa PostgreSQL: jalur fallback in-memory + repository di-mock.
Padanan PostgreSQL ada di tests/test_catalog.py (TestCatalogSearchInputs).
"""
import os
import unittest
from unittest.mock import patch, MagicMock

from fastapi.testclient import TestClient
from sqlalchemy.exc import DataError, OperationalError

from app.main import app
from app.core.db import get_db
from app.repositories import catalog_repo

FALLBACK_ENV = {"APP_ENV": "test", "ALLOW_CATALOG_FALLBACK": "true", "RENDER": ""}
PROD_ENV = {"APP_ENV": "production", "ALLOW_CATALOG_FALLBACK": "false", "RENDER": ""}


def _fake_session():
    yield MagicMock()


def _no_session():
    yield None


class _MockedDbCase(unittest.TestCase):
    """Router dengan session palsu; repository diganti mock."""

    def setUp(self):
        self.client = TestClient(app)
        app.dependency_overrides[get_db] = _fake_session

    def tearDown(self):
        app.dependency_overrides.pop(get_db, None)


class TestNulInput(_MockedDbCase):
    """#52 - NUL di search/brand tidak boleh menjadi 503."""

    def test_nul_is_stripped_before_reaching_repository(self):
        with patch.dict(os.environ, PROD_ENV), \
             patch.object(catalog_repo, "get_catalog_products", return_value=([], 0)) as repo:
            res = self.client.get("/api/products?search=a%00b&brand=%00")
        self.assertEqual(res.status_code, 200, res.text)
        kwargs = repo.call_args.kwargs
        self.assertEqual(kwargs["search"], "ab")
        self.assertEqual(kwargs["brand"], "")

    def test_nul_in_tags_is_stripped_before_reaching_repository(self):
        with patch.dict(os.environ, PROD_ENV), \
             patch.object(catalog_repo, "get_catalog_products", return_value=([], 0)) as repo:
            res = self.client.get("/api/products?tags=a%00b")
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(repo.call_args.kwargs["tags"], "ab")

    def test_nul_in_tags_with_driver_value_error_is_not_503(self):
        """psycopg2 melempar ValueError untuk NUL; setelah dibersihkan, repository tidak melihat NUL lagi."""
        def fake_repo(**kwargs):
            for v in kwargs.values():
                if isinstance(v, str) and "\x00" in v:
                    raise ValueError("A string literal cannot contain NUL (0x00) characters.")
            return [], 0
        with patch.dict(os.environ, PROD_ENV), \
             patch.object(catalog_repo, "get_catalog_products", side_effect=fake_repo):
            res = self.client.get("/api/products?tags=a%00b")
        self.assertNotEqual(res.status_code, 503, res.text)
        self.assertEqual(res.status_code, 200)

    def test_nul_in_product_id_is_not_503(self):
        with patch.dict(os.environ, PROD_ENV), \
             patch.object(catalog_repo, "get_product_by_id", return_value=None) as repo:
            res = self.client.get("/api/products/sm-001%00")
        self.assertEqual(res.status_code, 404, res.text)
        self.assertEqual(repo.call_args.args[1], "sm-001")

    def test_data_error_is_422_not_503(self):
        err = DataError("stmt", {}, Exception("invalid data"))
        with patch.dict(os.environ, PROD_ENV), \
             patch.object(catalog_repo, "get_catalog_products", side_effect=err):
            res = self.client.get("/api/products?search=x")
        self.assertEqual(res.status_code, 422, res.text)

    def test_connection_error_in_production_stays_503(self):
        err = OperationalError("stmt", {}, Exception("connection refused"))
        with patch.dict(os.environ, PROD_ENV), \
             patch.object(catalog_repo, "get_catalog_products", side_effect=err):
            res = self.client.get("/api/products?search=x")
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.json()["detail"], "Database service unavailable")


class TestFallbackNulInput(unittest.TestCase):
    def test_fallback_nul_search_returns_200(self):
        app.dependency_overrides[get_db] = _no_session
        try:
            with patch.dict(os.environ, FALLBACK_ENV):
                res = TestClient(app).get("/api/products?search=a%00b&brand=%00")
        finally:
            app.dependency_overrides.pop(get_db, None)
        self.assertEqual(res.status_code, 200, res.text)


class TestWildcardAndTrim(_MockedDbCase):
    """#53 - wildcard di-escape dan spasi tepi dipotong."""

    def test_escape_like_escapes_wildcards_and_backslash(self):
        self.assertEqual(catalog_repo._escape_like("a%b_c\\d"), "a\\%b\\_c\\\\d")
        self.assertEqual(catalog_repo._escape_like("iphone"), "iphone")

    def test_router_trims_search_and_brand(self):
        with patch.dict(os.environ, PROD_ENV), \
             patch.object(catalog_repo, "get_catalog_products", return_value=([], 0)) as repo:
            self.client.get("/api/products?search=%20%20iphone%20%20&brand=%20Apple%20")
        self.assertEqual(repo.call_args.kwargs["search"], "iphone")
        self.assertEqual(repo.call_args.kwargs["brand"], "Apple")


class TestFallbackWildcardAndTrim(unittest.TestCase):
    def _get(self, qs):
        app.dependency_overrides[get_db] = _no_session
        try:
            with patch.dict(os.environ, FALLBACK_ENV):
                res = TestClient(app).get("/api/products?" + qs)
        finally:
            app.dependency_overrides.pop(get_db, None)
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()

    def test_percent_search_matches_nothing(self):
        # "%" is a literal, never a wildcard: only products that really contain a percent sign match.
        from app.data.fallback_catalog import get_all_products, search_products
        expected = len(search_products("%"))
        total = self._get("search=%25")["total"]
        self.assertEqual(total, expected)
        self.assertLess(total, len(get_all_products()))

    def test_percent_brand_matches_nothing(self):
        self.assertEqual(self._get("brand=sam%25")["total"], 0)

    def test_padded_search_equals_plain_search(self):
        plain = self._get("search=iphone")
        self.assertGreater(plain["total"], 0)
        padded = self._get("search=%20%20iphone%20%20")
        self.assertEqual(padded["total"], plain["total"])


class TestSortByNameCaseInsensitive(unittest.TestCase):
    """#54 - sort_by=name tidak boleh membedakan huruf besar/kecil (jalur fallback)."""

    def test_fallback_name_sort_is_casefolded(self):
        app.dependency_overrides[get_db] = _no_session
        try:
            with patch.dict(os.environ, FALLBACK_ENV):
                res = TestClient(app).get("/api/products?sort_by=name&per_page=100")
        finally:
            app.dependency_overrides.pop(get_db, None)
        self.assertEqual(res.status_code, 200, res.text)
        names = [p["name"] for p in res.json()["products"]]
        self.assertGreater(len(names), 1)
        self.assertEqual(names, sorted(names, key=str.casefold))
        # iPhone / iPad (huruf kecil di awal) tidak boleh jatuh setelah 'Xiaomi'
        lowered = [n.casefold() for n in names]
        self.assertLess(lowered.index(next(n for n in lowered if n.startswith("ip"))),
                        lowered.index(next(n for n in lowered if n.startswith("xiaomi"))))


if __name__ == "__main__":
    unittest.main()
