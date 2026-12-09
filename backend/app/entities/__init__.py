"""
CompareBuy — SQLAlchemy Database Entities
Implements all 10 persistent domain models specified in requirement-revisi.md.
"""
from sqlalchemy import (
    Column, String, Integer, BigInteger, Float, Boolean,
    DateTime, Date, ForeignKey, Text, JSON, CheckConstraint,
    UniqueConstraint, Index, func
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from app.core.db import Base

JSON_VALUE = JSON().with_variant(JSONB, "postgresql")


class Brand(Base):
    __tablename__ = "brands"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.current_timestamp())

    products = relationship("Product", back_populates="brand", cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint("length(trim(name)) > 0", name="ck_brand_name_nonempty"),
    )


class Product(Base):
    __tablename__ = "products"

    id = Column(String(50), primary_key=True)
    name = Column(String(255), nullable=False, index=True)
    brand_id = Column(Integer, ForeignKey("brands.id", ondelete="RESTRICT"), nullable=False, index=True)
    category = Column(String(50), nullable=False, index=True)
    price = Column(BigInteger, nullable=False, index=True)
    image_url = Column(Text, default="")
    description = Column(Text, default="")
    release_year = Column(Integer, default=2024, nullable=False)

    score_performance = Column(Integer, default=50, nullable=False)
    score_camera = Column(Integer, default=50, nullable=False)
    score_battery = Column(Integer, default=50, nullable=False)
    score_display = Column(Integer, default=50, nullable=False)
    score_build_quality = Column(Integer, default=50, nullable=False)
    score_value = Column(Integer, default=50, nullable=False)
    score_audio = Column(Integer, default=50, nullable=False)
    score_software = Column(Integer, default=50, nullable=False)

    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.current_timestamp())
    updated_at = Column(DateTime(timezone=True), server_default=func.current_timestamp(), onupdate=func.current_timestamp())

    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_product_price_non_negative"),
        CheckConstraint("release_year >= 1900", name="ck_product_release_year_valid"),
        CheckConstraint("length(trim(name)) > 0", name="ck_product_name_nonempty"),
        CheckConstraint(
            "category IN ('smartphone', 'laptop', 'tablet', 'tws', 'smartwatch')",
            name="ck_product_category_valid"
        ),
        CheckConstraint("score_performance >= 0 AND score_performance <= 100", name="ck_product_score_perf"),
        CheckConstraint("score_camera >= 0 AND score_camera <= 100", name="ck_product_score_cam"),
        CheckConstraint("score_battery >= 0 AND score_battery <= 100", name="ck_product_score_batt"),
        CheckConstraint("score_display >= 0 AND score_display <= 100", name="ck_product_score_disp"),
        CheckConstraint("score_build_quality >= 0 AND score_build_quality <= 100", name="ck_product_score_build"),
        CheckConstraint("score_value >= 0 AND score_value <= 100", name="ck_product_score_val"),
        CheckConstraint("score_audio >= 0 AND score_audio <= 100", name="ck_product_score_aud"),
        CheckConstraint("score_software >= 0 AND score_software <= 100", name="ck_product_score_soft"),
    )

    brand = relationship("Brand", back_populates="products")
    specs = relationship("ProductSpecs", uselist=False, back_populates="product", cascade="all, delete-orphan")
    review_sentiment = relationship("ReviewSentiment", uselist=False, back_populates="product", cascade="all, delete-orphan")
    warranty = relationship("WarrantyInfo", uselist=False, back_populates="product", cascade="all, delete-orphan")
    tags = relationship("Tag", secondary="product_tags", back_populates="products")
    marketplace_links = relationship("MarketplaceLink", back_populates="product", cascade="all, delete-orphan")
    marketplace_prices = relationship("MarketplacePrice", back_populates="product", cascade="all, delete-orphan")


class ProductSpecs(Base):
    __tablename__ = "product_specs"

    product_id = Column(String(50), ForeignKey("products.id", ondelete="CASCADE"), primary_key=True)
    specifications = Column(JSON_VALUE, nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.current_timestamp(), onupdate=func.current_timestamp())

    product = relationship("Product", back_populates="specs")


class ReviewSentiment(Base):
    __tablename__ = "review_sentiments"

    product_id = Column(String(50), ForeignKey("products.id", ondelete="CASCADE"), primary_key=True)
    overall_score = Column(Float, nullable=False)
    total_reviews = Column(Integer, default=0, nullable=False)
    pros = Column(JSON_VALUE, default=list, nullable=False)
    cons = Column(JSON_VALUE, default=list, nullable=False)
    summary = Column(Text, default="", nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.current_timestamp(), onupdate=func.current_timestamp())

    __table_args__ = (
        CheckConstraint("overall_score >= 0.0 AND overall_score <= 5.0", name="ck_review_overall_score"),
        CheckConstraint("total_reviews >= 0", name="ck_review_total_reviews"),
    )

    product = relationship("Product", back_populates="review_sentiment")


class WarrantyInfo(Base):
    __tablename__ = "warranty_infos"

    product_id = Column(String(50), ForeignKey("products.id", ondelete="CASCADE"), primary_key=True)
    duration_months = Column(Integer, default=12, nullable=False)
    coverage = Column(Text, default="", nullable=False)
    claim_ease = Column(Integer, default=7, nullable=False)
    official_service_centers = Column(Integer, default=0, nullable=False)
    score = Column(Float, default=0.0, nullable=False)

    # Revision 6 structured columns (strictly nullable, no fake defaults)
    parts_warranty_months = Column(Integer, nullable=True)
    labor_warranty_months = Column(Integer, nullable=True)
    warranty_type = Column(String(100), nullable=True)
    battery_warranty_months = Column(Integer, nullable=True)
    charger_warranty_months = Column(Integer, nullable=True)
    service_type = Column(String(50), nullable=True)
    warranty_source_url = Column(String(255), nullable=True)
    verification_status = Column(String(100), nullable=True)

    updated_at = Column(DateTime(timezone=True), server_default=func.current_timestamp(), onupdate=func.current_timestamp())

    __table_args__ = (
        CheckConstraint("duration_months >= 0", name="ck_warranty_duration_months"),
        CheckConstraint("claim_ease >= 1 AND claim_ease <= 10", name="ck_warranty_claim_ease"),
        CheckConstraint("official_service_centers >= 0", name="ck_warranty_service_centers"),
        CheckConstraint("score >= 0.0 AND score <= 100.0", name="ck_warranty_score_range"),
        CheckConstraint("parts_warranty_months IS NULL OR parts_warranty_months >= 0", name="ck_warranty_parts_months"),
        CheckConstraint("labor_warranty_months IS NULL OR labor_warranty_months >= 0", name="ck_warranty_labor_months"),
        CheckConstraint("battery_warranty_months IS NULL OR battery_warranty_months >= 0", name="ck_warranty_battery_months"),
        CheckConstraint("charger_warranty_months IS NULL OR charger_warranty_months >= 0", name="ck_warranty_charger_months"),
    )

    product = relationship("Product", back_populates="warranty")


class Tag(Base):
    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False, index=True)

    products = relationship("Product", secondary="product_tags", back_populates="tags")

    __table_args__ = (
        CheckConstraint("length(trim(name)) > 0", name="ck_tag_name_nonempty"),
    )


class ProductTag(Base):
    __tablename__ = "product_tags"

    product_id = Column(String(50), ForeignKey("products.id", ondelete="CASCADE"), primary_key=True)
    tag_id = Column(Integer, ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True)

    __table_args__ = (
        Index("ix_product_tag_pair", "product_id", "tag_id"),
    )


class Marketplace(Base):
    __tablename__ = "marketplaces"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)

    links = relationship("MarketplaceLink", back_populates="marketplace", cascade="all, delete-orphan")
    prices = relationship("MarketplacePrice", back_populates="marketplace", cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint("length(trim(code)) > 0", name="ck_marketplace_code_nonempty"),
    )


class MarketplaceLink(Base):
    __tablename__ = "marketplace_links"

    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(String(50), ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    marketplace_id = Column(Integer, ForeignKey("marketplaces.id", ondelete="CASCADE"), nullable=False)
    url = Column(Text, nullable=False)

    __table_args__ = (
        UniqueConstraint("product_id", "marketplace_id", name="uq_product_marketplace_link"),
        CheckConstraint(
            "url LIKE 'http://%' OR url LIKE 'https://%'",
            name="ck_marketplace_link_http_url"
        ),
    )

    product = relationship("Product", back_populates="marketplace_links")
    marketplace = relationship("Marketplace", back_populates="links")


class MarketplacePrice(Base):
    __tablename__ = "marketplace_prices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(String(50), ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    marketplace_id = Column(Integer, ForeignKey("marketplaces.id", ondelete="CASCADE"), nullable=False)
    price = Column(BigInteger, nullable=False)
    seller = Column(String(255), default="")
    url = Column(Text, nullable=False)
    available = Column(Boolean, default=True, nullable=False)
    source = Column(String(20), nullable=False, default="fallback")  # scraped | fallback | serpapi | brand_jsonld
    captured_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint("price > 0", name="ck_marketplace_price_positive"),
        CheckConstraint(
            "source IN ('scraped', 'fallback', 'serpapi', 'brand_jsonld')",
            name="ck_marketplace_price_source"
        ),
        CheckConstraint(
            "url LIKE 'http://%' OR url LIKE 'https://%'",
            name="ck_marketplace_price_http_url"
        ),
        Index("ix_product_mkt_captured", "product_id", "marketplace_id", "captured_at"),
    )

    product = relationship("Product", back_populates="marketplace_prices")
    marketplace = relationship("Marketplace", back_populates="prices")


class ExternalReview(Base):
    """Curated external review (link-first, minimal excerpt) attached to a catalog product."""
    __tablename__ = "external_reviews"

    id = Column(String(64), primary_key=True)
    product_id = Column(String(50), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    platform = Column(String(32), nullable=False, index=True)
    author = Column(String(120), nullable=False)
    title = Column(String(240), nullable=True)
    excerpt = Column(Text, nullable=False)
    sentiment = Column(String(16), nullable=True)
    language = Column(String(8), nullable=False)
    published_at = Column(Date, nullable=False)
    source_url = Column(String(512), nullable=False)
    captured_at = Column(Date, nullable=False)
    verified_by = Column(String(32), nullable=False)
    source_type = Column(String(32), nullable=False)

    __table_args__ = (
        UniqueConstraint("product_id", "source_url", name="uq_external_review_product_url"),
        CheckConstraint(
            "platform IN ('youtube', 'reddit', 'gsmarena', 'x', 'tokopedia', 'shopee', 'kaskus', "
            "'jagatreview', 'yangcanggih')",
            name="ck_external_review_platform",
        ),
        CheckConstraint(
            "sentiment IS NULL OR sentiment IN ('positive', 'mixed', 'negative')",
            name="ck_external_review_sentiment",
        ),
        CheckConstraint("language IN ('id', 'en')", name="ck_external_review_language"),
        CheckConstraint(
            "verified_by IN ('api-check', 'browser-check', 'manual-curation')",
            name="ck_external_review_verified_by",
        ),
        CheckConstraint(
            "source_type IN ('video_review', 'editorial_review', 'community_post', 'user_comment')",
            name="ck_external_review_source_type",
        ),
        CheckConstraint("length(trim(author)) > 0", name="ck_external_review_author_nonempty"),
        CheckConstraint(
            "length(excerpt) >= 10 AND length(excerpt) <= 400",
            name="ck_external_review_excerpt_length",
        ),
        CheckConstraint("substr(source_url, 1, 8) = 'https://'", name="ck_external_review_https"),
    )
