"""
CompareBuy — Tests: real-time review feed sync (Atom/RSS parsing, matching, idempotent upsert, workflow, script).

No network (httpx.MockTransport) and in-memory SQLite.
"""
import os
import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from tests import _pretty  # noqa: F401

import httpx
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.db import Base
from app.entities import Brand, ExternalReview as ReviewEntity, Product
from app.services import feed_sync as fs
from app.services.external_reviews import is_safe_source_url

TODAY = date(2026, 12, 9)

PRODUCTS = [
    fs.CatalogProduct("sm-008", "Samsung Galaxy S25 Ultra", "Samsung"),
    fs.CatalogProduct("sm-007", "Samsung Galaxy S25", "Samsung"),
    fs.CatalogProduct("lp-007", "Apple MacBook Air 13-inch M4", "Apple"),
    fs.CatalogProduct("tb-007", "Xiaomi Pad 7", "Xiaomi"),
    fs.CatalogProduct("sm-001", "Samsung Galaxy S24 Ultra", "Samsung"),
]

ATOM = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/" xmlns="http://www.w3.org/2005/Atom">
 <entry>
  <title>REVIEW Samsung Galaxy S25 Ultra: Layak Beli?</title>
  <link rel="alternate" href="https://www.youtube.com/watch?v=AAA111"/>
  <author><name>Jagat Review</name></author>
  <published>2026-12-01T10:00:00+00:00</published>
  <media:group><media:description>Ulasan lengkap Galaxy S25 Ultra: performa, kamera, baterai, dan layar setelah dipakai dua minggu penuh.</media:description></media:group>
 </entry>
 <entry>
  <title>Galaxy S25 vs Galaxy S25 Ultra, pilih mana? Review</title>
  <link rel="alternate" href="https://www.youtube.com/watch?v=BBB222"/>
  <author><name>X</name></author><published>2026-12-02T10:00:00+00:00</published>
 </entry>
 <entry>
  <title>Bocoran harga Galaxy S25 Ultra</title>
  <link rel="alternate" href="https://www.youtube.com/watch?v=CCC333"/>
  <author><name>X</name></author><published>2026-12-03T10:00:00+00:00</published>
 </entry>
 <entry>
  <title>Review MacBook Air M4 setelah sebulan</title>
  <link rel="alternate" href="https://www.youtube.com/watch?v=DDD444"/>
  <author><name>DroidLime</name></author><published>2026-12-04T10:00:00+00:00</published>
 </entry>
 <entry><title>Review Xiaomi Pad 7 ada tanggal rusak</title><link rel="alternate" href="https://www.youtube.com/watch?v=EEE555"/><published>bukan tanggal</published></entry>
</feed>"""

RSS = b"""<?xml version="1.0"?>
<rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/"><channel>
 <item><title>Xiaomi Pad 7 review: a great value tablet</title>
  <link>https://www.gsmarena.com/xiaomi_pad_7-review-2800.php</link>
  <pubDate>Mon, 08 Dec 2026 09:00:00 +0000</pubDate>
  <dc:creator>GSMArena Team</dc:creator>
  <description>&lt;p&gt;The Xiaomi Pad 7 &lt;b&gt;brings&lt;/b&gt; a 3.2K display and a big battery at a low price.&lt;/p&gt;&lt;script&gt;x()&lt;/script&gt;</description></item>
 <item><title>Xiaomi Pad 7 launch event recap</title><link>https://www.gsmarena.com/x.php</link><pubDate>Mon, 08 Dec 2026 09:00:00 +0000</pubDate></item>
</channel></rss>"""


class TestParsing(unittest.TestCase):
    def test_atom_entries(self):
        entries = fs.parse_feed(ATOM, "atom")
        self.assertEqual(len(entries), 4)  # entry with an invalid date is dropped
        self.assertEqual(entries[0].url, "https://www.youtube.com/watch?v=AAA111")
        self.assertEqual(entries[0].published, date(2026, 12, 1))
        self.assertIn("Ulasan lengkap", entries[0].summary)

    def test_rss_items(self):
        entries = fs.parse_feed(RSS, "rss")
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0].author, "GSMArena Team")
        self.assertEqual(entries[0].published, date(2026, 12, 8))

    def test_hostile_or_broken_xml_yields_nothing(self):
        bomb = b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;&a;">]><rss><channel><item><title>&b;</title></item></channel></rss>'
        for payload in (bomb, b"<rss><channel>", b"", b"not xml", b"x" * (fs.MAX_FEED_BYTES + 1)):
            self.assertEqual(fs.parse_feed(payload, "rss"), [])
            self.assertEqual(fs.parse_feed(payload, "atom"), [])


class TestMatching(unittest.TestCase):
    def m(self, title):
        match = fs.match_product(title, PRODUCTS)
        return match.id if match else None

    def test_matches_exact_product(self):
        self.assertEqual(self.m("REVIEW Samsung Galaxy S25 Ultra: Layak Beli?"), "sm-008")
        self.assertEqual(self.m("Galaxy S25 review"), "sm-007")

    def test_base_model_does_not_claim_ultra_and_vice_versa(self):
        self.assertEqual(self.m("Galaxy S25 Ultra hands-on"), "sm-008")
        self.assertIsNone(self.m("Galaxy S25 Plus review"))
        self.assertNotEqual(self.m("Galaxy S24 Ultra review"), "sm-008")

    def test_comparisons_are_ambiguous_and_skipped(self):
        self.assertIsNone(self.m("Galaxy S25 vs Galaxy S24 Ultra review"))

    def test_inch_filler_alias(self):
        self.assertEqual(self.m("Review MacBook Air M4 setelah sebulan"), "lp-007")
        self.assertEqual(self.m("MacBook Air 13-inch M4 review"), "lp-007")

    def test_unrelated_titles_and_short_aliases(self):
        self.assertIsNone(self.m("Cara memilih HP murah 2026"))
        self.assertIsNone(self.m(""))

    def test_review_keyword_filter(self):
        for ok in ("REVIEW X", "Ulasan lengkap", "Kesan pertama Y", "Hands-on Z", "First impressions", "Unboxing"):
            self.assertTrue(fs.looks_like_review(ok), ok)
        for bad in ("Bocoran harga", "Launch event recap"):
            self.assertFalse(fs.looks_like_review(bad), bad)


class TestBuildReview(unittest.TestCase):
    def test_atom_entry_becomes_valid_review(self):
        feed = next(f for f in fs.FEEDS if f.key == "yt-jagatreview")
        entry = fs.parse_feed(ATOM, "atom")[0]
        review = fs.build_review(feed, entry, PRODUCTS[0], TODAY)
        self.assertRegex(review.id, r"^rev-sm-008-youtube-[0-9a-f]{10}$")
        self.assertEqual((review.platform, review.source_type, review.language, review.verified_by),
                         ("youtube", "video_review", "id", "api-check"))
        self.assertEqual(review.published_at, date(2026, 12, 1))
        self.assertTrue(10 <= len(review.excerpt) <= 400)
        self.assertEqual(review.id, fs.build_review(feed, entry, PRODUCTS[0], TODAY).id)  # deterministic

    def test_rss_description_is_sanitised_and_capped(self):
        feed = next(f for f in fs.FEEDS if f.key == "rss-gsmarena")
        entry = fs.parse_feed(RSS, "rss")[0]
        review = fs.build_review(feed, entry, PRODUCTS[3], TODAY)
        self.assertNotIn("<", review.excerpt)
        self.assertNotIn("x()", review.excerpt)
        long_entry = fs.FeedEntry("Review Xiaomi Pad 7", "https://www.gsmarena.com/l.php", TODAY, "a", "word " * 300)
        self.assertLessEqual(len(fs.build_review(feed, long_entry, PRODUCTS[3], TODAY).excerpt), 400)

    def test_untrusted_urls_are_rejected(self):
        feed = next(f for f in fs.FEEDS if f.key == "yt-gadgetin")
        for url in ("http://www.youtube.com/watch?v=1", "https://evil.example/watch?v=1", "https://www.gsmarena.com/x.php"):
            entry = fs.FeedEntry("Review Galaxy S25 Ultra", url, TODAY, "a", "")
            self.assertIsNone(fs.build_review(feed, entry, PRODUCTS[0], TODAY), url)

    def test_all_feed_urls_are_https_and_whitelisted_hosts(self):
        self.assertEqual(len(fs.FEEDS), 7)
        for feed in fs.FEEDS:
            self.assertTrue(feed.url.startswith("https://"), feed.key)
            self.assertTrue(is_safe_source_url(feed.url, feed.platform), feed.key)


class _DbCase(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

        @event.listens_for(self.engine, "connect")
        def _fk(dbapi_conn, _):
            dbapi_conn.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        with self.Session() as db:
            brands = {}
            for p in PRODUCTS:
                if p.brand not in brands:
                    brands[p.brand] = Brand(name=p.brand)
                    db.add(brands[p.brand])
                    db.flush()
                db.add(Product(id=p.id, name=p.name, brand_id=brands[p.brand].id, category="smartphone", price=1))
            db.commit()

    def tearDown(self):
        self.engine.dispose()

    def client(self, routes):
        def handler(request):
            body = routes.get(str(request.url))
            if body is None:
                return httpx.Response(404)
            if isinstance(body, Exception):
                raise body
            return httpx.Response(200, content=body)
        return httpx.Client(transport=httpx.MockTransport(handler))


class TestSync(_DbCase):
    def routes(self):
        by_key = {f.key: f.url for f in fs.FEEDS}
        return {by_key["yt-jagatreview"]: ATOM, by_key["rss-gsmarena"]: RSS,
                by_key["yt-dkid"]: httpx.ConnectError("down"), by_key["yt-gadgetin"]: b"<broken"}

    def run_sync(self):
        with self.Session() as db:
            stats = fs.sync_feeds(db, PRODUCTS, self.client(self.routes()), today=TODAY)
            db.commit()
        return stats

    def test_sync_inserts_matching_reviews_and_survives_bad_feeds(self):
        stats = self.run_sync()
        self.assertEqual((stats["feeds_ok"], stats["feeds_failed"]), (2, 5))
        self.assertEqual(stats["inserted"], 3)  # S25 Ultra + MacBook (youtube) + Xiaomi Pad 7 (gsmarena)
        with self.Session() as db:
            rows = db.query(ReviewEntity).order_by(ReviewEntity.id).all()
            self.assertEqual(sorted((r.product_id, r.platform) for r in rows),
                             [("lp-007", "youtube"), ("sm-008", "youtube"), ("tb-007", "gsmarena")])
            self.assertTrue(all(r.source_url.startswith("https://") for r in rows))

    def test_sync_is_idempotent(self):
        self.run_sync()
        stats = self.run_sync()
        self.assertEqual((stats["inserted"], stats["existing"]), (0, 3))
        with self.Session() as db:
            self.assertEqual(db.query(ReviewEntity).count(), 3)

    def test_existing_curated_review_is_not_overwritten(self):
        url = "https://www.youtube.com/watch?v=AAA111"
        with self.Session() as db:
            db.add(ReviewEntity(id="rev-sm008-yt-curated", product_id="sm-008", platform="youtube", author="Kurator",
                                excerpt="Kutipan kurasi manual yang tidak boleh berubah.", language="id",
                                published_at=date(2026, 1, 1), source_url=url, captured_at=date(2026, 1, 1),
                                verified_by="manual-curation", source_type="video_review"))
            db.commit()
        self.run_sync()
        with self.Session() as db:
            row = db.query(ReviewEntity).filter_by(source_url=url).one()
            self.assertEqual((row.id, row.author, row.verified_by), ("rev-sm008-yt-curated", "Kurator", "manual-curation"))

    def test_unknown_products_are_skipped_by_foreign_key_guard(self):
        ghost = [fs.CatalogProduct("zz-999", "Samsung Galaxy S25 Ultra", "Samsung")]
        with self.Session() as db:
            stats = fs.sync_feeds(db, ghost, self.client(self.routes()), today=TODAY)
            db.commit()
            self.assertEqual(db.query(ReviewEntity).count(), 0)
        self.assertGreaterEqual(stats["rejected"], 1)


class TestWorkflowAndScript(unittest.TestCase):
    ROOT = Path(__file__).resolve().parents[2]

    def test_workflow_schedule_and_secret_handling(self):
        text = (self.ROOT / ".github" / "workflows" / "realtime-sync.yml").read_text(encoding="utf-8")
        self.assertIn('cron: "0 */12 * * *"', text)
        self.assertIn("workflow_dispatch", text)
        self.assertIn("secrets.DATABASE_URL", text)
        self.assertIn("contents: read", text)
        self.assertIn("Secret DATABASE_URL belum diisi", text)
        self.assertNotRegex(text, r"postgres(ql)?(\+\w+)?://")
        self.assertNotRegex(text, r"(?i)api[_-]?key\s*[:=]\s*[A-Za-z0-9]{12,}")

    def test_script_exits_cleanly_without_database(self):
        sys.path.insert(0, str(self.ROOT / "backend" / "scripts"))
        import sync_realtime_feeds
        with patch("app.core.db.SessionLocal", None):
            self.assertEqual(sync_realtime_feeds.main(), 0)


if __name__ == "__main__":
    unittest.main()
