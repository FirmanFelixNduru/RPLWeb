"""
CompareBuy — Tests: curated external reviews (validation, seed, endpoint).

Runs on in-memory SQLite (no network, no PostgreSQL needed). PostgreSQL schema is
exercised separately in CI through `alembic upgrade head`.
"""
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from tests import _pretty  # noqa: F401

from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.db import Base, get_db
from app.entities import Brand, Product, ExternalReview as ExternalReviewEntity
from app.repositories import external_review_repo as repo
from app.schemas import ExternalReview
from app.services.external_reviews import (
    ALLOWED_DOMAINS, is_safe_source_url, sanitize_text,
)


def _review(**overrides):
    data = {
        "id": "rev-test-01",
        "product_id": "sm-001",
        "platform": "youtube",
        "author": "Channel",
        "title": "Judul video",
        "excerpt": "Kutipan singkat yang valid.",
        "sentiment": "positive",
        "language": "id",
        "published_at": "2024-02-09",
        "source_url": "https://www.youtube.com/watch?v=abc",
        "captured_at": "2026-12-02",
        "verified_by": "api-check",
        "source_type": "video_review",
    }
    data.update(overrides)
    return data


class TestUrlValidation(unittest.TestCase):
    def test_accepts_every_allowed_domain_with_https(self):
        for host in ALLOWED_DOMAINS:
            self.assertTrue(is_safe_source_url(f"https://{host}/path?x=1"), host)

    def test_rejects_non_https_schemes(self):
        for url in ("http://www.youtube.com/watch?v=1", "javascript:alert(1)",
                    "data:text/html,x", "ftp://youtube.com/x", "//youtube.com/x", ""):
            self.assertFalse(is_safe_source_url(url), url)

    def test_rejects_lookalike_and_subdomain_hosts(self):
        for url in ("https://evil-youtube.com/x", "https://youtube.com.evil.io/x",
                    "https://m.youtube.com/x", "https://youtube.co/x",
                    "https://notyoutube.com/x", "https://shopee.com/x"):
            self.assertFalse(is_safe_source_url(url), url)

    def test_rejects_userinfo_port_and_unsafe_characters(self):
        for url in ("https://youtube.com@evil.io/x", "https://user:pw@www.youtube.com/x",
                    "https://www.youtube.com:8443/x", "https://www.youtube.com/a b",
                    "https://www.youtube.com/x\n", "https://www.youtube.com/\"onload",
                    "https://www.youtube.com\\@evil.io/", "https://www.youtube.com/<x>"):
            self.assertFalse(is_safe_source_url(url), repr(url))

    def test_rejects_non_string_and_overlong(self):
        self.assertFalse(is_safe_source_url(None))
        self.assertFalse(is_safe_source_url(123))
        self.assertFalse(is_safe_source_url("https://www.youtube.com/" + "a" * 600))

    def test_hostname_is_case_insensitive_but_exact(self):
        self.assertTrue(is_safe_source_url("https://WWW.YouTube.com/watch?v=1"))

    def test_platform_must_match_host(self):
        self.assertTrue(is_safe_source_url("https://youtu.be/abc", "youtube"))
        self.assertFalse(is_safe_source_url("https://www.gsmarena.com/x.php", "youtube"))
        self.assertFalse(is_safe_source_url("https://www.youtube.com/x", "unknown"))


class TestSanitize(unittest.TestCase):
    def test_strips_tags_and_control_chars(self):
        self.assertEqual(sanitize_text("<b>Bagus</b>\x00 sekali\x07!"), "Bagus sekali !")

    def test_strips_entity_encoded_tags(self):
        self.assertNotIn("<", sanitize_text("&lt;script&gt;alert(1)&lt;/script&gt;ok"))

    def test_collapses_whitespace_and_zero_width(self):
        self.assertEqual(sanitize_text("  a \n\t b​ c  "), "a b c")


class TestSchema(unittest.TestCase):
    def test_valid_review(self):
        r = ExternalReview(**_review())
        self.assertEqual(r.platform, "youtube")

    def test_sanitises_text_fields(self):
        r = ExternalReview(**_review(author="<i>Ann</i>\x00", excerpt="<script>x</script>Ulasan bagus sekali"))
        self.assertEqual(r.author, "Ann")
        self.assertEqual(r.excerpt, "xUlasan bagus sekali")

    def test_excerpt_limits(self):
        ExternalReview(**_review(excerpt="a" * 400))
        with self.assertRaises(ValidationError):
            ExternalReview(**_review(excerpt="a" * 401))
        with self.assertRaises(ValidationError):
            ExternalReview(**_review(excerpt="pendek"))
        with self.assertRaises(ValidationError):
            ExternalReview(**_review(excerpt="<b></b>        "))

    def test_rejects_bad_urls_and_mismatched_platform(self):
        for url in ("http://www.youtube.com/x", "https://evil.io/x", "https://www.gsmarena.com/x.php"):
            with self.assertRaises(ValidationError):
                ExternalReview(**_review(source_url=url))

    def test_rejects_bad_enums_and_id(self):
        for field, value in (("platform", "facebook"), ("sentiment", "great"), ("language", "fr"),
                             ("verified_by", "trust-me"), ("source_type", "ad"), ("id", "BAD ID")):
            with self.assertRaises(ValidationError, msg=field):
                ExternalReview(**_review(**{field: value}))

    def test_blank_author_rejected_and_blank_title_becomes_none(self):
        with self.assertRaises(ValidationError):
            ExternalReview(**_review(author="  <b></b> "))
        self.assertIsNone(ExternalReview(**_review(title="  ")).title)


class TestSeedFile(unittest.TestCase):
    def test_seed_file_is_valid_and_complete(self):
        reviews = repo.load_seed_reviews()
        self.assertEqual(len(reviews), 146)
        self.assertEqual(len({r.id for r in reviews}), 146)
        self.assertEqual(len({(r.product_id, r.source_url) for r in reviews}), 146)
        self.assertEqual({r.platform for r in reviews}, {"youtube", "gsmarena"})

    def test_every_catalog_product_has_at_least_three_reviews(self):
        from collections import Counter
        from app.data.fallback_catalog import ALL_PRODUCTS as PRODUCTS
        counts = Counter(r.product_id for r in repo.load_seed_reviews())
        catalog_ids = {p.id for p in PRODUCTS}
        self.assertEqual(len(catalog_ids), 48)
        self.assertEqual(set(counts), catalog_ids)
        for pid in catalog_ids:
            self.assertGreaterEqual(counts[pid], 3, pid)

    def test_every_seed_url_passes_the_validator(self):
        for r in repo.load_seed_reviews():
            self.assertTrue(is_safe_source_url(r.source_url, r.platform), r.id)
            self.assertLessEqual(len(r.excerpt), 400, r.id)

    def test_seed_json_has_no_markup_or_control_characters(self):
        import json
        import re
        bad = re.compile(r"[<>\x00-\x08\x0b-\x1f\x7f-\x9f]")
        for item in json.load(open(repo.SEED_PATH, encoding="utf-8")):
            for field in ("author", "title", "excerpt"):
                self.assertIsNone(bad.search(item.get(field) or ""), f"{item['id']}.{field}")


class _DbCase(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )

        @event.listens_for(self.engine, "connect")
        def _fk(dbapi_conn, _):
            dbapi_conn.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        with self.Session() as db:
            brand = Brand(name="TestBrand")
            db.add(brand)
            db.flush()
            for pid in ("sm-001", "sm-002", "other-1"):
                db.add(Product(id=pid, name=f"P {pid}", brand_id=brand.id, category="smartphone", price=1))
            db.commit()
        app.dependency_overrides.clear()
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()
        self.engine.dispose()

    def override_db(self):
        def _get():
            db = self.Session()
            try:
                yield db
            finally:
                db.close()
        app.dependency_overrides[get_db] = _get


class TestSeeding(_DbCase):
    def test_seed_is_idempotent(self):
        with self.Session() as db:
            first = repo.seed_external_reviews(db)
            db.commit()
            second = repo.seed_external_reviews(db)
            db.commit()
            self.assertEqual(first, {"inserted": 8, "updated": 0, "skipped_missing_product": 138})
            self.assertEqual(second, {"inserted": 0, "updated": 8, "skipped_missing_product": 138})
            self.assertEqual(db.query(ExternalReviewEntity).count(), 8)

    def test_seed_updates_changed_row_and_skips_unknown_product(self):
        with self.Session() as db:
            repo.seed_external_reviews(db)
            db.commit()
            changed = ExternalReview(**_review(id="rev-sm001-yt-01", excerpt="Kutipan sudah diperbarui."))
            orphan = ExternalReview(**_review(id="rev-zz-01", product_id="zz-999"))
            stats = repo.seed_external_reviews(db, [changed, orphan])
            db.commit()
            self.assertEqual(stats, {"inserted": 0, "updated": 1, "skipped_missing_product": 1})
            self.assertEqual(db.get(ExternalReviewEntity, "rev-sm001-yt-01").excerpt, "Kutipan sudah diperbarui.")
            self.assertEqual(db.query(ExternalReviewEntity).count(), 8)


class TestDbConstraints(_DbCase):
    def _row(self, **overrides):
        values = _review(id="rev-c-01")
        values.update(overrides)
        from datetime import date
        values["published_at"] = date.fromisoformat(values["published_at"])
        values["captured_at"] = date.fromisoformat(values["captured_at"])
        return ExternalReviewEntity(**values)

    def test_db_rejects_http_url_and_bad_enum_and_long_excerpt(self):
        for overrides in ({"source_url": "http://www.youtube.com/x"}, {"platform": "myspace"},
                          {"excerpt": "a" * 401}, {"excerpt": "short"}, {"author": "   "}):
            with self.Session() as db:
                db.add(self._row(**overrides))
                with self.assertRaises(IntegrityError, msg=str(overrides)):
                    db.commit()

    def test_unique_product_and_url(self):
        with self.Session() as db:
            db.add(self._row())
            db.commit()
            db.add(self._row(id="rev-c-02"))
            with self.assertRaises(IntegrityError):
                db.commit()

    def test_fk_requires_existing_product(self):
        with self.Session() as db:
            db.add(self._row(product_id="nope"))
            with self.assertRaises(IntegrityError):
                db.commit()


class TestEndpoint(_DbCase):
    def setUp(self):
        super().setUp()
        with self.Session() as db:
            repo.seed_external_reviews(db)
            db.commit()
        self.override_db()
        self.env = patch.dict(os.environ, {"APP_ENV": "development", "ALLOW_CATALOG_FALLBACK": ""})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        super().tearDown()

    def get(self, pid="sm-001", **params):
        return self.client.get(f"/api/products/{pid}/external-reviews", params=params)

    def test_lists_reviews_newest_first_with_all_fields(self):
        r = self.get()
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(len(body), 4)
        dates = [x["published_at"] for x in body]
        self.assertEqual(dates, sorted(dates, reverse=True))
        self.assertEqual(
            set(body[0]),
            {"id", "product_id", "platform", "author", "title", "excerpt", "sentiment", "language",
             "published_at", "source_url", "captured_at", "verified_by", "source_type"},
        )
        self.assertTrue(all(x["source_url"].startswith("https://") for x in body))

    def test_filters_platform_language_limit(self):
        self.assertEqual({x["platform"] for x in self.get(platform="gsmarena").json()}, {"gsmarena"})
        self.assertEqual({x["language"] for x in self.get(language="id").json()}, {"id"})
        self.assertEqual(len(self.get(limit=1).json()), 1)
        self.assertEqual(len(self.get(platform="youtube", language="en").json()), 1)

    def test_only_own_product(self):
        self.assertEqual({x["product_id"] for x in self.get("sm-002").json()}, {"sm-002"})
        self.assertEqual(self.get("other-1").json(), [])

    def test_invalid_params_are_422(self):
        for params in ({"platform": "myspace"}, {"language": "fr"}, {"limit": 0}, {"limit": 51}):
            self.assertEqual(self.get(**params).status_code, 422, params)

    def test_unknown_product_is_404(self):
        self.assertEqual(self.get("zz-999").status_code, 404)

    def test_unsafe_rows_in_db_are_not_returned(self):
        with self.Session() as db:
            db.add(ExternalReviewEntity(
                id="rev-bad-01", product_id="sm-001", platform="youtube", author="x",
                excerpt="Kutipan jahat dengan tautan di domain lain.", language="en",
                published_at=__import__("datetime").date(2030, 1, 1), source_url="https://evil.example/x",
                captured_at=__import__("datetime").date(2030, 1, 1), verified_by="manual-curation",
                source_type="video_review"))
            db.commit()
        ids = [x["id"] for x in self.get().json()]
        self.assertNotIn("rev-bad-01", ids)
        self.assertEqual(len(ids), 4)

    def test_database_error_is_503_in_production(self):
        class Boom:
            def query(self, *a, **k):
                raise RuntimeError("db down")

        def _get():
            yield Boom()

        app.dependency_overrides[get_db] = _get
        with patch.dict(os.environ, {"APP_ENV": "production"}):
            self.assertEqual(self.get().status_code, 503)

    def test_no_database_serves_seed_only_when_fallback_allowed(self):
        app.dependency_overrides[get_db] = lambda: None
        with patch.dict(os.environ, {"APP_ENV": "production"}):
            self.assertEqual(self.get().status_code, 503)
        with patch.dict(os.environ, {"APP_ENV": "development", "ALLOW_CATALOG_FALLBACK": "true"}):
            r = self.get()
            self.assertEqual(r.status_code, 200)
            self.assertEqual(len(r.json()), 4)
            self.assertEqual(self.get("zz-999").status_code, 404)


if __name__ == "__main__":
    unittest.main()
