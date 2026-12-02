"""
CompareBuy — External Reviews Router
Curated, link-first external reviews with platform attribution.
"""
import logging
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.db import get_db, is_fallback_allowed
from app.data.fallback_catalog import get_product_by_id as get_fallback_product
from app.repositories import external_review_repo
from app.schemas import ExternalPlatform, ExternalReview

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["external-reviews"])


def _clean_id(value: str) -> str:
    return value.replace("\x00", "").strip()


@router.get("/products/{product_id}/external-reviews", response_model=list[ExternalReview])
def list_external_reviews(
    product_id: str,
    platform: Optional[ExternalPlatform] = Query(None, description="Filter by source platform"),
    language: Optional[Literal["id", "en"]] = Query(None, description="Filter by review language"),
    limit: int = Query(10, ge=1, le=50),
    db: Optional[Session] = Depends(get_db),
):
    """List curated external reviews for a product, newest first."""
    product_id = _clean_id(product_id)

    if db is not None:
        try:
            if external_review_repo.product_exists(db, product_id):
                return external_review_repo.get_external_reviews(
                    db, product_id, platform=platform, language=language, limit=limit
                )
            if not is_fallback_allowed():
                raise HTTPException(status_code=404, detail="Product not found")
        except HTTPException:
            raise
        except Exception as e:
            logger.error("Database query failed in list_external_reviews: %s", type(e).__name__)
            if not is_fallback_allowed():
                raise HTTPException(status_code=503, detail="Database service unavailable") from None

    if not is_fallback_allowed():
        raise HTTPException(status_code=503, detail="Database service unavailable")

    # Dev/test fallback (explicitly permitted): serve the curated seed from memory.
    if not get_fallback_product(product_id):
        raise HTTPException(status_code=404, detail="Product not found")
    return external_review_repo.get_seed_reviews(
        product_id, platform=platform, language=language, limit=limit
    )
