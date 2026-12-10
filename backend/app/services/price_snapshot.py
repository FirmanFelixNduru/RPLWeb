"""
CompareBuy — PostgreSQL stale-while-revalidate price snapshots.

`get_prices()` serves the newest live snapshot from PostgreSQL first (survives Render spin-down):

* fresh (age <= PRICE_SNAPSHOT_TTL_HOURS, default 168): returned as is;
* stale: returned immediately while one background refresh runs (SerpAPI / brand JSON-LD);
* missing: providers are tried inline, then the legacy marketplace scraper (`price_cache`).

Snapshots written by the legacy fallback (`source='fallback'`) never count as live data.
"""
import asyncio
import logging
import os
import time
from datetime import datetime, timedelta, timezone
from typing import Awaitable, Callable, Optional

from app.core.db import get_app_env
from app.repositories import price_repo
from app.schemas import MarketplacePrice, MarketplacePriceSource, PriceResponse
from app.services import offer_rules, price_providers, scraper

logger = logging.getLogger(__name__)

DEFAULT_TTL_HOURS = 168
_serpapi_calls_in_process = 0
_refreshing: set[str] = set()
_EMPTY_RETRY_SECONDS = 6 * 3600
_empty_until: dict[str, float] = {}
_background_tasks: set[asyncio.Task] = set()


def get_snapshot_ttl_hours() -> float:
    raw = os.getenv("PRICE_SNAPSHOT_TTL_HOURS", "").strip()
    try:
        value = float(raw)
    except ValueError:
        return DEFAULT_TTL_HOURS
    return value if value > 0 else DEFAULT_TTL_HOURS


def legacy_scraper_enabled() -> bool:
    """The slow HTML marketplace scraper is opt-in (ENABLE_LEGACY_HTML_SCRAPER=true); tests keep it on."""
    raw = os.getenv("ENABLE_LEGACY_HTML_SCRAPER", "").strip().lower()
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    return get_app_env() == "test"


async def _reference_only(product_id: str, product_name: str) -> PriceResponse:
    return scraper.build_price_response(product_id, product_name, [])


def _brand_of(product_name: str) -> str:
    parts = product_name.split()
    return parts[0].lower() if parts else ""


def providers_available(product_name: str) -> bool:
    # Test runs (APP_ENV=test) never perform live provider HTTP, whatever the environment variables say.
    if get_app_env() == "test":
        return False
    return price_providers.get_serpapi_key() is not None or price_providers.brand_supported(_brand_of(product_name))


def _month_start(now: datetime) -> datetime:
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


async def serpapi_budget_left() -> bool:
    """True when this month's SerpAPI usage (DB count or in-process count, whichever is higher) is under budget."""
    if price_providers.get_serpapi_key() is None:
        return False
    used_db = await scraper._run_blocking(price_repo.count_serpapi_calls_since, _month_start(datetime.now(timezone.utc)))
    return max(used_db, _serpapi_calls_in_process) < price_providers.get_serpapi_monthly_budget()


def _label(captured: datetime, stale: bool) -> str:
    text = captured.astimezone(scraper.WIB).strftime("%Y-%m-%d %H:%M:%S WIB")
    return f"{text} (data lama, sedang diperbarui)" if stale else text


def _to_response(
    product_id: str, product_name: str, rows: list[dict], ttl_hours: float
) -> Optional[tuple[PriceResponse, bool]]:
    offers = [
        MarketplacePrice(
            marketplace=r["marketplace"], price=r["price"], url=r["url"], seller=r["seller"],
            available=r["available"], source=MarketplacePriceSource(r["source"]),
            captured_at=r["captured_at"].isoformat(),
        )
        for r in rows
    ]
    # Old rows are filtered and deduplicated on read, so nothing has to be deleted from the database.
    offers = offer_rules.clean_live_offers(product_id, offers, guard_scraped=True)
    if not offers:
        return None
    newest = max(datetime.fromisoformat(o.captured_at) for o in offers)
    stale = datetime.now(timezone.utc) - newest > timedelta(hours=ttl_hours)
    return scraper.build_price_response(product_id, product_name, offers, now_label=_label(newest, stale)), stale


async def read_snapshot(product_id: str, product_name: str) -> Optional[tuple[PriceResponse, bool]]:
    """Return (response, is_stale) from PostgreSQL, or None when there is no usable live snapshot."""
    ttl = get_snapshot_ttl_hours()
    # Offers older than the TTL (relative to the newest snapshot) are dropped; a fully stale set is still served.
    rows = await scraper._run_blocking(price_repo.read_live_snapshots, product_id, ttl)
    if not rows:
        return None
    try:
        return _to_response(product_id, product_name, rows, ttl)
    except Exception as exc:
        logger.warning("Unusable price snapshot for %s: %s", product_id, type(exc).__name__)
        return None


def _persist(product_id: str, offers: list[MarketplacePrice]) -> None:
    for offer in offers:
        price_repo.save_price_snapshot(
            product_id=product_id, marketplace_code=offer.marketplace.lower(), price=offer.price,
            seller=offer.seller, url=str(offer.url), available=offer.available,
            source=offer.source.value, captured_at=offer.captured_at,
        )


async def refresh(product_id: str, product_name: str) -> Optional[PriceResponse]:
    """Query providers, store the offers as snapshots, and return the response (None if no offers)."""
    global _serpapi_calls_in_process
    offers: list[MarketplacePrice] = []
    offers += await price_providers.fetch_brand_offers(_brand_of(product_name), product_name)
    if await serpapi_budget_left():
        _serpapi_calls_in_process += 1
        offers += await price_providers.fetch_serpapi_offers(
            product_name, product=offer_rules.catalog_product(product_id)
        )
    offers = offer_rules.clean_live_offers(product_id, offers)  # deduplicate before writing too
    if not offers:
        return None
    await scraper._run_blocking(_persist, product_id, offers)
    return scraper.build_price_response(product_id, product_name, offers, now_label=_label(datetime.now(timezone.utc), False))


async def prewarm(products: list[tuple[str, str]], *, force: bool = False) -> dict:
    """Fill live snapshots for (product_id, name) pairs; idempotent and safe against provider failures.

    Products whose snapshot is still fresh are skipped unless `force`, which keeps the SerpAPI budget intact.
    """
    stats = {"refreshed": 0, "fresh": 0, "no_offers": 0, "failed": 0}
    for product_id, product_name in products:
        try:
            if not force:
                snapshot = await read_snapshot(product_id, product_name)
                if snapshot is not None and not snapshot[1]:
                    stats["fresh"] += 1
                    continue
            result = await refresh(product_id, product_name)
        except Exception as exc:
            logger.warning("Price prewarm failed for %s: %s", product_id, type(exc).__name__)
            stats["failed"] += 1
            continue
        stats["refreshed" if result is not None else "no_offers"] += 1
    return stats


async def _background_refresh(product_id: str, product_name: str) -> None:
    try:
        await refresh(product_id, product_name)
    except Exception as exc:
        logger.warning("Background price refresh failed for %s: %s", product_id, type(exc).__name__)
    finally:
        _refreshing.discard(product_id)


def _schedule_refresh(product_id: str, product_name: str) -> None:
    if product_id in _refreshing:
        return
    _refreshing.add(product_id)
    task = asyncio.create_task(_background_refresh(product_id, product_name))
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)


async def get_prices(
    product_id: str,
    product_name: str,
    legacy: Callable[[str, str], Awaitable[PriceResponse]],
) -> PriceResponse:
    legacy_on = legacy_scraper_enabled()
    if not legacy_on:
        legacy = _reference_only  # instant, labelled fallback offers instead of a 15-35 s HTML scrape
    snapshot = await read_snapshot(product_id, product_name)

    if snapshot is not None:
        response, stale = snapshot
        if not stale:
            return response
        if providers_available(product_name):
            _schedule_refresh(product_id, product_name)
            return response
        if not legacy_on:
            return response  # no provider and no scraper: the stale live snapshot beats reference prices
        try:
            return await legacy(product_id, product_name)
        except Exception:
            return response  # serve the stale snapshot rather than failing

    # A product whose providers just returned nothing usable is not queried again for a while: it protects
    # the SerpAPI budget when every listing is filtered out.
    if providers_available(product_name) and _empty_until.get(product_id, 0) <= time.monotonic():
        refreshed = await refresh(product_id, product_name)
        if refreshed is not None:
            return refreshed
        _empty_until[product_id] = time.monotonic() + _EMPTY_RETRY_SECONDS
    return await legacy(product_id, product_name)


async def aclose() -> None:
    """Cancel in-flight background refreshes (application shutdown)."""
    tasks = list(_background_tasks)
    for task in tasks:
        task.cancel()
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)
    _refreshing.clear()
