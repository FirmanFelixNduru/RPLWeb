"""
CompareBuy — Tests: modular catalog batches, 48-product seed and 146 curated reviews (SQLite, no network).
"""
import json
import os
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from tests import _pretty  # noqa: F401

from sqlalchemy import create_engine, event, func
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.db import Base
from app.data import catalog_loader
from app.data.fallback_catalog import ALL_PRODUCTS as PRODUCTS
from app.entities import ExternalReview as ReviewEntity, Product as ProductEntity
from app.repositories import external_review_repo as repo

BATCH_1_IDS = {"sm-008", "lp-007", "tb-007", "tw-005", "sw-005"}


def _batch_item(pid="zz-001"):
    base = json.loads((catalog_loader.BATCH_DIR / "batch_1.json").read_text(encoding="utf-8"))["products"][0]
    return {**base, "id": pid}


class TestCatalogLoader(unittest.TestCase):
    def test_batch_1_is_part_of_the_catalog(self):
        ids = [p.id for p in PRODUCTS]
        self.assertEqual(len(ids), 48)
        self.assertEqual(len(set(ids)), 48)
        self.assertTrue(BATCH_1_IDS <= set(ids))
        self.assertEqual({p.id: p.release_year for p in PRODUCTS if p.id in BATCH_1_IDS}, {i: 2025 for i in BATCH_1_IDS})
        self.assertEqual(len({p.category.value for p in PRODUCTS if p.id in BATCH_1_IDS}), 5)

    def test_every_product_has_a_real_https_photo(self):
        for p in PRODUCTS:
            url = p.image or p.image_url or ""
            self.assertTrue(url.startswith("https://"), p.id)
            self.assertNotIn(".svg", url.lower(), p.id)
            self.assertNotIn("placeholder", url.lower(), p.id)

    def test_loader_accepts_dict_and_list_files_in_name_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "b.json").write_text(json.dumps([_batch_item("zz-002")]), encoding="utf-8")
            Path(tmp, "a.json").write_text(json.dumps({"products": [_batch_item("zz-001")]}), encoding="utf-8")
            Path(tmp, "ignored.txt").write_text("x", encoding="utf-8")
            self.assertEqual([p.id for p in catalog_loader.load_catalog_batches(Path(tmp))], ["zz-001", "zz-002"])

    def test_loader_rejects_duplicates_and_invalid_products(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.json").write_text(json.dumps([_batch_item("zz-001"), _batch_item("zz-001")]), encoding="utf-8")
            with self.assertRaises(ValueError):
                catalog_loader.load_catalog_batches(Path(tmp))
        with tempfile.TemporaryDirectory() as tmp:
            bad = _batch_item("zz-003")
            bad["category"] = "refrigerator"
            Path(tmp, "a.json").write_text(json.dumps([bad]), encoding="utf-8")
            with self.assertRaises(ValueError):
                catalog_loader.load_catalog_batches(Path(tmp))

    def test_empty_directory_yields_no_products(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(catalog_loader.load_catalog_batches(Path(tmp)), [])


class TestSeedingAllProducts(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

        @event.listens_for(self.engine, "connect")
        def _fk(dbapi_conn, _):
            dbapi_conn.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def tearDown(self):
        self.engine.dispose()

    def run_seed(self):
        import seed
        with patch.object(seed, "engine", self.engine), patch.object(seed, "SessionLocal", self.Session):
            return seed.seed_database()

    def counts(self):
        with self.Session() as db:
            return (db.query(ProductEntity).count(), db.query(ReviewEntity).count(),
                    db.query(func.count(func.distinct(ReviewEntity.product_id))).scalar())

    def test_seed_loads_48_products_and_146_reviews_and_is_idempotent(self):
        self.assertTrue(self.run_seed())
        self.assertEqual(self.counts(), (48, 146, 48))
        self.assertTrue(self.run_seed())
        self.assertEqual(self.counts(), (48, 146, 48))

    def test_every_product_has_at_least_three_reviews_in_the_database(self):
        self.run_seed()
        with self.Session() as db:
            per_product = Counter(r.product_id for r in db.query(ReviewEntity).all())
        self.assertEqual(set(per_product), {p.id for p in PRODUCTS})
        self.assertTrue(all(n >= 3 for n in per_product.values()))

    def test_batch_reviews_are_valid_and_cover_new_products(self):
        reviews = repo.load_seed_reviews()
        self.assertEqual({r.product_id for r in reviews} & BATCH_1_IDS, BATCH_1_IDS)
        self.assertEqual(sum(1 for r in reviews if r.product_id in BATCH_1_IDS), 15)


if __name__ == "__main__":
    unittest.main()
