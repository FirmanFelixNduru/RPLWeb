"""
CompareBuy — Real-time review feed sync (YouTube Atom + tech RSS) into `external_reviews`.

Public XML feeds only (no API key, no scraping). For every entry the title is matched against the
catalog product names; matching entries become link-first `ExternalReview` rows (validated by the same
Pydantic schema and domain allow-list as curated data). The upsert is idempotent: an existing
`(product_id, source_url)` is never touched, so curated rows are never overwritten.
"""
import hashlib
import html
import logging
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Iterable, Optional
from urllib.parse import urlparse

import httpx
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.entities import ExternalReview as ExternalReviewEntity
from app.schemas import ExternalReview
from app.services.external_reviews import sanitize_text

logger = logging.getLogger(__name__)

MAX_FEED_BYTES = 2_000_000
USER_AGENT = "CompareBuy-FeedSync/1.0 (public RSS/Atom reader)"
HTTP_TIMEOUT = httpx.Timeout(15.0, connect=5.0)

ATOM = "{http://www.w3.org/2005/Atom}"
MEDIA = "{http://search.yahoo.com/mrss/}"
DC = "{http://purl.org/dc/elements/1.1/}"


@dataclass(frozen=True)
class Feed:
    key: str
    url: str
    kind: str  # "atom" | "rss"
    platform: str
    source_type: str
    language: str
    author: str


def _yt(channel_id: str) -> str:
    return f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"


FEEDS: tuple[Feed, ...] = (
    Feed("yt-gadgetin", _yt("UC1dI4tO13ApuSX0QeX8pHng"), "atom", "youtube", "video_review", "id", "GadgetIn"),
    Feed("yt-jagatreview", _yt("UCbyVnlQdFIcdViuoPIPK68A"), "atom", "youtube", "video_review", "id", "Jagat Review"),
    Feed("yt-dkid", _yt("UCN4NEg52XVGn_itFQqlESFA"), "atom", "youtube", "video_review", "id", "DKID Media"),
    Feed("yt-droidlime", _yt("UCtaSWbg8OHxg6h10axQXV-g"), "atom", "youtube", "video_review", "id", "DroidLime"),
    Feed("rss-gsmarena", "https://www.gsmarena.com/rss-news-reviews.php3", "rss", "gsmarena",
         "editorial_review", "en", "GSMArena Team"),
    Feed("rss-jagatreview", "https://www.jagatreview.com/feed/", "rss", "jagatreview",
         "editorial_review", "id", "Jagat Review"),
    Feed("rss-yangcanggih", "https://www.yangcanggih.com/feed/", "rss", "yangcanggih",
         "editorial_review", "id", "YangCanggih"),
)

REVIEW_KEYWORDS = ("review", "ulasan", "hands-on", "hands on", "kesan pertama", "first impression", "unboxing")
_VARIANT_WORDS = {"ultra", "plus", "pro", "max", "fe", "lite", "mini", "+"}
_FILLER = {"inch"}


@dataclass(frozen=True)
class FeedEntry:
    title: str
    url: str
    published: date
    author: str
    summary: str


@dataclass(frozen=True)
class CatalogProduct:
    id: str
    name: str
    brand: str


# ── Parsing ───────────────────────────────────────────────────────────────
def _parse_xml(payload: bytes) -> Optional[ET.Element]:
    """Parse untrusted XML; DTDs/entities are refused outright (entity-expansion attacks)."""
    if len(payload) > MAX_FEED_BYTES:
        return None
    lowered = payload.lower()
    if b"<!doctype" in lowered or b"<!entity" in lowered:
        return None
    try:
        return ET.fromstring(payload)
    except ET.ParseError:
        return None


def _to_date(value: Optional[str]) -> Optional[date]:
    if not value:
        return None
    value = value.strip()
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        pass
    try:
        return parsedate_to_datetime(value).date()
    except (TypeError, ValueError):
        return None


def parse_feed(payload: bytes, kind: str) -> list[FeedEntry]:
    root = _parse_xml(payload)
    if root is None:
        return []
    entries: list[FeedEntry] = []
    if kind == "atom":
        for entry in root.iter(f"{ATOM}entry"):
            link = next((l.get("href") for l in entry.findall(f"{ATOM}link") if l.get("rel", "alternate") == "alternate"), None)
            published = _to_date(entry.findtext(f"{ATOM}published"))
            title = entry.findtext(f"{ATOM}title") or ""
            author = entry.findtext(f"{ATOM}author/{ATOM}name") or ""
            summary = entry.findtext(f"{MEDIA}group/{MEDIA}description") or ""
            if link and published and title.strip():
                entries.append(FeedEntry(title, link, published, author, summary))
    else:
        for item in root.iter("item"):
            link = (item.findtext("link") or "").strip()
            published = _to_date(item.findtext("pubDate"))
            title = item.findtext("title") or ""
            author = item.findtext(f"{DC}creator") or ""
            summary = item.findtext("description") or ""
            if link and published and title.strip():
                entries.append(FeedEntry(title, link, published, author, summary))
    return entries


# ── Matching ──────────────────────────────────────────────────────────────
def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9+]+", text.lower())


def alias_token_lists(product: CatalogProduct) -> list[list[str]]:
    """Full name, brand-less name, and a variant without 'NN inch' fillers (longest first)."""
    full = _tokens(product.name)
    brand = _tokens(product.brand)
    brandless = full[len(brand):] if full[:len(brand)] == brand else full
    variants = [full, brandless]
    stripped: list[str] = []
    for i, token in enumerate(brandless):
        if token in _FILLER:
            if stripped and stripped[-1].isdigit():
                stripped.pop()
            continue
        stripped.append(token)
    variants.append(stripped)
    unique = [v for n, v in enumerate(variants) if v and v not in variants[:n]]
    return sorted(unique, key=len, reverse=True)


def _contains_sequence(haystack: list[str], needle: list[str]) -> Optional[int]:
    for i in range(len(haystack) - len(needle) + 1):
        if haystack[i:i + len(needle)] == needle:
            return i
    return None


def match_product(title: str, products: Iterable[CatalogProduct]) -> Optional[CatalogProduct]:
    """The single product the title is about, or None (no match, or ambiguous such as 'A vs B')."""
    title_tokens = _tokens(title)
    matches: dict[str, CatalogProduct] = {}
    for product in products:
        for alias in alias_token_lists(product):
            if len(alias) < 2:
                continue
            at = _contains_sequence(title_tokens, alias)
            if at is None:
                continue
            following = title_tokens[at + len(alias)] if at + len(alias) < len(title_tokens) else None
            if following in _VARIANT_WORDS and following not in alias:
                continue  # "Galaxy S25" must not claim a "Galaxy S25 Ultra" video
            matches[product.id] = product
            break
    return next(iter(matches.values())) if len(matches) == 1 else None


def looks_like_review(title: str) -> bool:
    lowered = title.lower()
    return any(k in lowered for k in REVIEW_KEYWORDS)


# ── Review construction ───────────────────────────────────────────────────
_ACTIVE_CONTENT_RE = re.compile(r"<(script|style)\b.*?</\1\s*>", re.S | re.I)


def _plain(value: str) -> str:
    """Drop script/style blocks including their text, then strip remaining markup."""
    unescaped = html.unescape(value or "")
    return sanitize_text(_ACTIVE_CONTENT_RE.sub(" ", unescaped))


def _excerpt(entry: FeedEntry) -> str:
    text = _plain(entry.summary)
    if len(text) < 30:
        text = sanitize_text(entry.title)
    if len(text) > 400:
        text = text[:399].rsplit(" ", 1)[0].rstrip(",.;:- ") + "…"
    return text


def build_review(feed: Feed, entry: FeedEntry, product: CatalogProduct, captured: date) -> Optional[ExternalReview]:
    digest = hashlib.sha1(entry.url.encode("utf-8")).hexdigest()[:10]
    try:
        return ExternalReview(
            id=f"rev-{product.id}-{feed.platform}-{digest}",
            product_id=product.id, platform=feed.platform,
            author=sanitize_text(entry.author) or feed.author,
            title=sanitize_text(entry.title)[:240], excerpt=_excerpt(entry), sentiment=None,
            language=feed.language, published_at=entry.published, source_url=entry.url,
            captured_at=captured, verified_by="api-check", source_type=feed.source_type,
        )
    except ValidationError:
        return None


# ── Fetch + upsert ────────────────────────────────────────────────────────
def fetch_feed(client: httpx.Client, feed: Feed) -> Optional[bytes]:
    parsed = urlparse(feed.url)
    if parsed.scheme != "https":
        return None
    try:
        response = client.get(feed.url)
        if response.status_code != 200 or len(response.content) > MAX_FEED_BYTES:
            logger.warning("Feed %s returned HTTP %s", feed.key, response.status_code)
            return None
        return response.content
    except Exception as exc:
        logger.warning("Feed %s failed: %s", feed.key, type(exc).__name__)
        return None


def upsert_reviews(db: Session, reviews: Iterable[ExternalReview]) -> dict:
    """Insert new reviews only; (product_id, source_url) and ids that already exist are left untouched."""
    stats = {"inserted": 0, "existing": 0, "rejected": 0}
    for review in reviews:
        exists = (
            db.query(ExternalReviewEntity.id)
            .filter(
                (ExternalReviewEntity.id == review.id)
                | ((ExternalReviewEntity.product_id == review.product_id)
                   & (ExternalReviewEntity.source_url == review.source_url))
            )
            .first()
        )
        if exists:
            stats["existing"] += 1
            continue
        try:
            with db.begin_nested():  # savepoint: one rejected row (e.g. unknown product) must not abort the run
                db.add(ExternalReviewEntity(**review.model_dump()))
                db.flush()
            stats["inserted"] += 1
        except IntegrityError:
            stats["rejected"] += 1
    return stats


def sync_feeds(
    db: Session,
    products: list[CatalogProduct],
    client: httpx.Client,
    feeds: Iterable[Feed] = FEEDS,
    today: Optional[date] = None,
) -> dict:
    """Pull every feed, match entries to products, and upsert. Never raises on a bad feed."""
    captured = today or datetime.now(timezone.utc).date()
    stats = {"feeds_ok": 0, "feeds_failed": 0, "entries": 0, "matched": 0, "invalid": 0, "inserted": 0, "existing": 0, "rejected": 0}
    for feed in feeds:
        payload = fetch_feed(client, feed)
        entries = parse_feed(payload, feed.kind) if payload is not None else None
        if not entries:
            stats["feeds_failed"] += 1
            continue
        stats["feeds_ok"] += 1
        built: list[ExternalReview] = []
        for entry in entries:
            stats["entries"] += 1
            if not looks_like_review(entry.title):
                continue
            product = match_product(entry.title, products)
            if product is None:
                continue
            stats["matched"] += 1
            review = build_review(feed, entry, product, captured)
            if review is None:
                stats["invalid"] += 1
                continue
            built.append(review)
        result = upsert_reviews(db, built)
        stats["inserted"] += result["inserted"]
        stats["existing"] += result["existing"]
        stats["rejected"] += result["rejected"]
    return stats


def make_client() -> httpx.Client:
    return httpx.Client(timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT}, follow_redirects=False)
