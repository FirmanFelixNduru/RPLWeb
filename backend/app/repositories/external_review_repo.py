"""
CompareBuy — External Review Repository
Reads curated external reviews and seeds them idempotently from the curated JSON file.
"""
import json
import logging
from pathlib import Path
from typing import Optional

from sqlalchemy import exists
from sqlalchemy.orm import Session

from app.entities import ExternalReview as ExternalReviewEntity, Product as ProductEntity
from app.schemas import ExternalReview
from app.services.external_reviews import is_safe_source_url

logger = logging.getLogger(__name__)

SEED_PATH = Path(__file__).resolve().parent.parent / "data" / "external_reviews_seed.json"

_FIELDS = (
    "product_id", "platform", "author", "title", "excerpt", "sentiment", "language",
    "published_at", "source_url", "captured_at", "verified_by", "source_type",
)


def load_seed_reviews(path: Path = SEED_PATH) -> list[ExternalReview]:
    """Load and strictly validate the curated seed file. Any invalid record raises."""
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    return [ExternalReview(**item) for item in raw]


def _filter_and_sort(
    reviews: list[ExternalReview],
    platform: Optional[str],
    language: Optional[str],
    limit: int,
) -> list[ExternalReview]:
    selected = [
        r for r in reviews
        if (platform is None or r.platform == platform)
        and (language is None or r.language == language)
    ]
    selected.sort(key=lambda r: r.id)
    selected.sort(key=lambda r: r.published_at, reverse=True)
    return selected[:limit]


def get_seed_reviews(
    product_id: str,
    platform: Optional[str] = None,
    language: Optional[str] = None,
    limit: int = 10,
) -> list[ExternalReview]:
    """In-memory view of the curated seed (dev/test fallback only)."""
    reviews = [r for r in load_seed_reviews() if r.product_id == product_id]
    return _filter_and_sort(reviews, platform, language, limit)


def product_exists(db: Session, product_id: str) -> bool:
    return bool(db.query(exists().where(ProductEntity.id == product_id)).scalar())


def get_external_reviews(
    db: Session,
    product_id: str,
    platform: Optional[str] = None,
    language: Optional[str] = None,
    limit: int = 10,
) -> list[ExternalReview]:
    """Return validated reviews, newest first. Rows failing validation are dropped (defence in depth)."""
    query = db.query(ExternalReviewEntity).filter(ExternalReviewEntity.product_id == product_id)
    if platform is not None:
        query = query.filter(ExternalReviewEntity.platform == platform)
    if language is not None:
        query = query.filter(ExternalReviewEntity.language == language)
    rows = query.order_by(ExternalReviewEntity.published_at.desc(), ExternalReviewEntity.id.asc()).all()

    result: list[ExternalReview] = []
    for row in rows:
        if not is_safe_source_url(row.source_url, row.platform):
            logger.warning("Skipping external review %s with unsafe source_url", row.id)
            continue
        try:
            result.append(ExternalReview(id=row.id, **{f: getattr(row, f) for f in _FIELDS}))
        except ValueError:
            logger.warning("Skipping invalid external review %s", row.id)
            continue
        if len(result) >= limit:
            break
    return result


def seed_external_reviews(db: Session, reviews: Optional[list[ExternalReview]] = None) -> dict:
    """Upsert curated reviews by id. Safe to run repeatedly. Skips reviews whose product is missing."""
    reviews = load_seed_reviews() if reviews is None else reviews
    stats = {"inserted": 0, "updated": 0, "skipped_missing_product": 0}
    for review in reviews:
        if not product_exists(db, review.product_id):
            stats["skipped_missing_product"] += 1
            continue
        values = {f: getattr(review, f) for f in _FIELDS}
        entity = db.get(ExternalReviewEntity, review.id)
        if entity is None:
            db.add(ExternalReviewEntity(id=review.id, **values))
            stats["inserted"] += 1
        else:
            for key, value in values.items():
                setattr(entity, key, value)
            stats["updated"] += 1
        db.flush()
    return stats
