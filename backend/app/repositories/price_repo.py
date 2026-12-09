"""
CompareBuy — Price Repository
Append-only marketplace price snapshots.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional
from sqlalchemy import distinct, func
from sqlalchemy.orm import Session
from app.core.db import SessionLocal
from app.entities import MarketplacePrice, Marketplace


def save_price_snapshot(
    product_id: str,
    marketplace_code: str,
    price: int,
    seller: str,
    url: str,
    available: bool = True,
    source: str = "fallback",
    captured_at: Optional[str] = None
) -> bool:
    """Save an append-only marketplace price observation snapshot."""
    if SessionLocal is None:
        return False

    db: Session = SessionLocal()
    try:
        mkt = db.query(Marketplace).filter(Marketplace.code == marketplace_code.lower()).first()
        if not mkt:
            mkt = Marketplace(code=marketplace_code.lower(), name=marketplace_code.title())
            db.add(mkt)
            db.flush()

        cap_time = datetime.fromisoformat(captured_at) if captured_at else datetime.now(timezone.utc)

        snapshot = MarketplacePrice(
            product_id=product_id,
            marketplace_id=mkt.id,
            price=price,
            seller=seller,
            url=str(url),
            available=available,
            source=source,
            captured_at=cap_time
        )
        db.add(snapshot)
        db.commit()
        return True
    except Exception:
        db.rollback()
        return False
    finally:
        db.close()


LIVE_SOURCES = ("scraped", "serpapi", "brand_jsonld")


def read_live_snapshots(product_id: str, max_age_hours: float) -> list[dict]:
    """Latest live (non-fallback) snapshot per marketplace within `max_age_hours` of the newest one.

    Returns [] when the database is unavailable or empty: callers must treat that as "no snapshot".
    """
    if SessionLocal is None:
        return []
    db: Session = SessionLocal()
    try:
        rows = (
            db.query(MarketplacePrice, Marketplace.name)
            .join(Marketplace, Marketplace.id == MarketplacePrice.marketplace_id)
            .filter(MarketplacePrice.product_id == product_id, MarketplacePrice.source.in_(LIVE_SOURCES))
            .order_by(MarketplacePrice.captured_at.desc(), MarketplacePrice.id.desc())
            .limit(200)
            .all()
        )
        if not rows:
            return []
        newest = _aware(rows[0][0].captured_at)
        cutoff = newest - timedelta(hours=max_age_hours)
        latest: dict[int, dict] = {}
        for price_row, marketplace_name in rows:
            captured = _aware(price_row.captured_at)
            if captured < cutoff or price_row.marketplace_id in latest:
                continue
            latest[price_row.marketplace_id] = {
                "marketplace": marketplace_name, "price": price_row.price, "seller": price_row.seller or "",
                "url": price_row.url, "available": bool(price_row.available),
                "source": price_row.source, "captured_at": captured,
            }
        return list(latest.values())
    except Exception:
        return []
    finally:
        db.close()


def count_serpapi_calls_since(since: datetime) -> int:
    """Approximate SerpAPI calls used: one distinct `captured_at` per refresh that stored offers."""
    if SessionLocal is None:
        return 0
    db: Session = SessionLocal()
    try:
        return int(
            db.query(func.count(distinct(MarketplacePrice.captured_at)))
            .filter(MarketplacePrice.source == "serpapi", MarketplacePrice.captured_at >= since)
            .scalar() or 0
        )
    except Exception:
        return 0
    finally:
        db.close()


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
