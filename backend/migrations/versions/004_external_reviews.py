"""Add external_reviews table (curated, link-first external reviews)."""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "004_external_reviews"
down_revision: Union[str, None] = "003_add_warranty_details"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "external_reviews",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("product_id", sa.String(length=50), nullable=False),
        sa.Column("platform", sa.String(length=32), nullable=False),
        sa.Column("author", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=240), nullable=True),
        sa.Column("excerpt", sa.Text(), nullable=False),
        sa.Column("sentiment", sa.String(length=16), nullable=True),
        sa.Column("language", sa.String(length=8), nullable=False),
        sa.Column("published_at", sa.Date(), nullable=False),
        sa.Column("source_url", sa.String(length=512), nullable=False),
        sa.Column("captured_at", sa.Date(), nullable=False),
        sa.Column("verified_by", sa.String(length=32), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("product_id", "source_url", name="uq_external_review_product_url"),
        sa.CheckConstraint(
            "platform IN ('youtube', 'reddit', 'gsmarena', 'x', 'tokopedia', 'shopee', 'kaskus')",
            name="ck_external_review_platform",
        ),
        sa.CheckConstraint(
            "sentiment IS NULL OR sentiment IN ('positive', 'mixed', 'negative')",
            name="ck_external_review_sentiment",
        ),
        sa.CheckConstraint("language IN ('id', 'en')", name="ck_external_review_language"),
        sa.CheckConstraint(
            "verified_by IN ('api-check', 'browser-check', 'manual-curation')",
            name="ck_external_review_verified_by",
        ),
        sa.CheckConstraint(
            "source_type IN ('video_review', 'editorial_review', 'community_post', 'user_comment')",
            name="ck_external_review_source_type",
        ),
        sa.CheckConstraint("length(trim(author)) > 0", name="ck_external_review_author_nonempty"),
        sa.CheckConstraint(
            "length(excerpt) >= 10 AND length(excerpt) <= 400",
            name="ck_external_review_excerpt_length",
        ),
        sa.CheckConstraint("substr(source_url, 1, 8) = 'https://'", name="ck_external_review_https"),
    )
    op.create_index(op.f("ix_external_reviews_product_id"), "external_reviews", ["product_id"], unique=False)
    op.create_index(op.f("ix_external_reviews_platform"), "external_reviews", ["platform"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_external_reviews_platform"), table_name="external_reviews")
    op.drop_index(op.f("ix_external_reviews_product_id"), table_name="external_reviews")
    op.drop_table("external_reviews")
