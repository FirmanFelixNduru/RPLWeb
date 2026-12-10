"""
CompareBuy — Legal real-time price providers.

* SerpAPI Google Shopping (`gl=id`): needs `SERPAPI_API_KEY`; without it the provider is simply off.
* Official brand JSON-LD (samsung.com/id): public `schema.org` Offer data, no key, no anti-bot bypass.

Both return validated `MarketplacePrice` offers and never raise: any network/parse problem yields `[]`.
The API key is only ever sent to SerpAPI and is never logged (errors are logged by type only).
"""
import json
import logging
import os
import re
import time
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse

import httpx
from pydantic import ValidationError

from app.schemas import MarketplacePrice, MarketplacePriceSource
from app.services import offer_rules
from app.services.scraper import parse_marketplace_price

logger = logging.getLogger(__name__)

SERPAPI_URL = "https://serpapi.com/search.json"
DEFAULT_SERPAPI_MONTHLY_BUDGET = 220  # safety margin under the 250/month free tier
MAX_OFFERS_PER_PRODUCT = 5
HTTP_TIMEOUT = httpx.Timeout(10.0, connect=5.0)
USER_AGENT = "CompareBuy/1.0 (price research; contact via repository)"

BRAND_LISTINGS = {
    "samsung": (
        "https://www.samsung.com/id/smartphones/all-smartphones/",
        "https://www.samsung.com/id/tablets/all-tablets/",
        "https://www.samsung.com/id/watches/all-watches/",
        "https://www.samsung.com/id/audio-sound/all-audio-sound/",
    ),
}
BRAND_HOSTS = {"samsung": ("samsung.com", "www.samsung.com")}
BRAND_MARKETPLACE_LABEL = {"samsung": "Samsung Indonesia"}
_BRAND_LISTING_TTL_SECONDS = 3600
_brand_listing_cache: dict[str, tuple[float, list[dict]]] = {}

_VARIANT_WORDS = {"ultra", "plus", "pro", "max", "fe", "lite", "mini", "+"}
_JSONLD_RE = re.compile(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', re.S | re.I)


def get_serpapi_key() -> Optional[str]:
    key = os.getenv("SERPAPI_API_KEY", "").strip()
    return key or None


def get_serpapi_monthly_budget() -> int:
    raw = os.getenv("SERPAPI_MONTHLY_BUDGET", "").strip()
    try:
        value = int(raw)
    except ValueError:
        return DEFAULT_SERPAPI_MONTHLY_BUDGET
    return value if value >= 0 else DEFAULT_SERPAPI_MONTHLY_BUDGET


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9+]+", text.lower())


def title_matches_product(product_name: str, title: str) -> bool:
    """All name tokens must be in the title, and the title must not name a different variant."""
    name_tokens = _tokens(product_name)
    title_tokens = _tokens(title)
    if not name_tokens or not title_tokens:
        return False
    if any(t not in title_tokens for t in name_tokens):
        return False
    extras = {t for t in title_tokens if t in _VARIANT_WORDS} - set(name_tokens)
    return not extras


# ── SerpAPI Google Shopping ────────────────────────────────────────────────
def parse_serpapi_results(payload: object, product_name: str, now_iso: str, product=None) -> list[MarketplacePrice]:
    """Turn a SerpAPI `shopping_results` payload into the cheapest valid offer per canonical marketplace.

    With the catalog `product`, listings for another configuration or outside the price band are rejected.
    """
    category = product.category.value if product is not None else ""
    if not isinstance(payload, dict):
        return []
    best: dict[str, MarketplacePrice] = {}
    for item in payload.get("shopping_results") or []:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "")
        merchant = str(item.get("source") or "").strip()[:50]
        raw_price = item.get("price")
        if raw_price is None and item.get("extracted_price") is not None:
            raw_price = f"Rp{int(item['extracted_price'])}"
        if not merchant or not isinstance(raw_price, str) or not title_matches_product(product_name, title):
            continue
        price = parse_marketplace_price(raw_price, listing_title=title, expected_product_name=product_name)
        if price is None:
            continue
        if offer_rules.has_negative_term(title, product_name, category):
            continue
        if product is not None and (
            offer_rules.configuration_conflicts(title, product) or not offer_rules.price_in_band(price, product.price)
        ):
            continue
        link = item.get("link") or item.get("product_link") or ""
        if not isinstance(link, str) or not link.startswith("https://") or len(link) > 2000:
            continue
        if offer_rules.is_foreign_merchant(merchant, link):
            continue
        name = offer_rules.canonical_marketplace(merchant)
        try:
            offer = MarketplacePrice(
                marketplace=name, price=price, url=link, seller=merchant, available=True,
                source=MarketplacePriceSource.SERPAPI, captured_at=now_iso,
                target_configuration="Hasil Google Shopping Indonesia",
            )
        except ValidationError:
            continue
        key = offer_rules.marketplace_key(name)
        if key not in best or offer.price < best[key].price:
            best[key] = offer
    return sorted(best.values(), key=lambda o: o.price)[:MAX_OFFERS_PER_PRODUCT]


async def fetch_serpapi_offers(
    product_name: str, *, client: Optional[httpx.AsyncClient] = None, product=None
) -> list[MarketplacePrice]:
    key = get_serpapi_key()
    if key is None:
        return []
    query = product_name
    if product is not None and product.category.value == "smartphone":
        storage = offer_rules.base_storage_gb(product)
        if storage:  # the base capacity sharpens Google Shopping without narrowing it too much
            query = f"{product_name} {storage // 1024}TB" if storage >= 1024 else f"{product_name} {storage}GB"
    params = {"engine": "google_shopping", "q": query, "gl": "id", "hl": "id",
              "currency": "IDR", "api_key": key}
    now_iso = datetime.now(timezone.utc).isoformat()
    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT})
    try:
        response = await http.get(SERPAPI_URL, params=params)
        if response.status_code != 200:
            logger.warning("SerpAPI returned HTTP %s", response.status_code)
            return []
        return parse_serpapi_results(response.json(), product_name, now_iso, product)
    except Exception as exc:  # never log the exception text: it can contain the request URL with the key
        logger.warning("SerpAPI request failed: %s", type(exc).__name__)
        return []
    finally:
        if owns_client:
            await http.aclose()


# ── Official brand JSON-LD ─────────────────────────────────────────────────
def _normalise_name(name: str) -> str:
    return " ".join(_tokens(name))


def _listing_key(name: str) -> str:
    """Normalised listing name without the variant note in parentheses, e.g. "(Wi-Fi)" or "(Bluetooth, 40 mm)"."""
    base = re.sub(r"\([^)]*\)", " ", name)
    return re.sub(r"\b(watch|buds)\s+(\d)", r"\1\2", _normalise_name(base))


def parse_brand_jsonld(html: str, brand: str) -> list[dict]:
    """Extract {name, price, url, available} from schema.org Product/Offer data (IDR only)."""
    allowed_hosts = BRAND_HOSTS.get(brand, ())
    found: list[dict] = []

    def visit(node: object) -> None:
        if isinstance(node, list):
            for child in node:
                visit(child)
            return
        if not isinstance(node, dict):
            return
        node_type = node.get("@type")
        types = node_type if isinstance(node_type, list) else [node_type]
        if "Product" in types:
            _collect_product(node)
        for key in ("itemListElement", "item", "@graph", "mainEntity"):
            if key in node:
                visit(node[key])

    def _collect_product(product: dict) -> None:
        name = product.get("name")
        offers = product.get("offers")
        offers = offers if isinstance(offers, list) else [offers]
        for offer in offers:
            if not isinstance(offer, dict) or offer.get("priceCurrency") != "IDR":
                continue
            try:
                price = int(float(str(offer.get("price")).replace(",", "")))
            except (TypeError, ValueError):
                continue
            url = str(product.get("@id") or product.get("url") or offer.get("url") or "")
            parsed = urlparse(url)
            if parsed.scheme != "https" or (parsed.hostname or "").lower() not in allowed_hosts:
                continue
            if not isinstance(name, str) or not name.strip() or not 50_000 <= price <= 150_000_000:
                continue
            availability = str(offer.get("availability") or "")
            found.append({"name": name.strip(), "price": price, "url": url,
                          "available": availability.endswith("InStock")})

    for block in _JSONLD_RE.findall(html or ""):
        try:
            visit(json.loads(block))
        except (ValueError, RecursionError):
            continue
    return found


def match_brand_offer(items: list[dict], brand: str, product_name: str, now_iso: str) -> Optional[MarketplacePrice]:
    """Cheapest available listing whose name equals the catalog name (brand prefix ignored)."""
    wanted = _listing_key(re.sub(rf"^{re.escape(brand)}\s+", "", product_name, flags=re.I))
    if not wanted:
        return None
    # Variants such as "(Wi-Fi)" or "(Bluetooth, 40 mm)" count; "(Samsung.com only)" listings and
    # differently named models ("5G", "FE+", "Classic") do not. The cheapest matching listing wins.
    candidates = [
        i for i in items
        if "only" not in i["name"].lower() and _listing_key(i["name"]) == wanted and i["available"]
    ]
    if not candidates:
        return None
    best = min(candidates, key=lambda i: i["price"])
    try:
        return MarketplacePrice(
            marketplace=BRAND_MARKETPLACE_LABEL[brand], price=best["price"], url=best["url"],
            seller=f"{BRAND_MARKETPLACE_LABEL[brand]} (resmi)", available=True,
            source=MarketplacePriceSource.BRAND_JSONLD, captured_at=now_iso,
            target_configuration="Harga resmi di situs brand (MSRP)",
        )
    except ValidationError:
        return None


def brand_supported(brand: str) -> bool:
    return (brand or "").strip().lower() in BRAND_LISTINGS


async def fetch_brand_offers(
    brand: str, product_name: str, *, client: Optional[httpx.AsyncClient] = None
) -> list[MarketplacePrice]:
    key = (brand or "").strip().lower()
    if key not in BRAND_LISTINGS:
        return []
    now = time.monotonic()
    cached = _brand_listing_cache.get(key)
    items: list[dict]
    if cached and now - cached[0] < _BRAND_LISTING_TTL_SECONDS:
        items = cached[1]
    else:
        items = []
        owns_client = client is None
        http = client or httpx.AsyncClient(
            timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT}, follow_redirects=False
        )
        try:
            for url in BRAND_LISTINGS[key]:
                try:
                    response = await http.get(url)
                except Exception as exc:  # one failing listing must not hide the others
                    logger.warning("Brand JSON-LD request failed: %s", type(exc).__name__)
                    continue
                if response.status_code == 200:
                    items.extend(parse_brand_jsonld(response.text, key))
        finally:
            if owns_client:
                await http.aclose()
        if items:
            _brand_listing_cache[key] = (now, items)
    offer = match_brand_offer(items, key, product_name, datetime.now(timezone.utc).isoformat())
    return [offer] if offer else []
