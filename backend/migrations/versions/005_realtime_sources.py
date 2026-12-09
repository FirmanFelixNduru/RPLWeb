"""Allow real-time price sources and the jagatreview/yangcanggih review platforms."""
from typing import Sequence, Union
from alembic import op


revision: str = "005_realtime_sources"
down_revision: Union[str, None] = "004_external_reviews"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OLD_SOURCES = "source IN ('scraped', 'fallback')"
NEW_SOURCES = "source IN ('scraped', 'fallback', 'serpapi', 'brand_jsonld')"
OLD_PLATFORMS = "platform IN ('youtube', 'reddit', 'gsmarena', 'x', 'tokopedia', 'shopee', 'kaskus')"
NEW_PLATFORMS = (
    "platform IN ('youtube', 'reddit', 'gsmarena', 'x', 'tokopedia', 'shopee', 'kaskus', "
    "'jagatreview', 'yangcanggih')"
)


def _swap(table: str, name: str, condition: str) -> None:
    with op.batch_alter_table(table) as batch:
        batch.drop_constraint(name, type_="check")
        batch.create_check_constraint(name, condition)


def upgrade() -> None:
    _swap("marketplace_prices", "ck_marketplace_price_source", NEW_SOURCES)
    _swap("external_reviews", "ck_external_review_platform", NEW_PLATFORMS)


def downgrade() -> None:
    # Rows using the new values must be removed first, otherwise the old CHECK cannot be re-added.
    op.execute("DELETE FROM marketplace_prices WHERE source IN ('serpapi', 'brand_jsonld')")
    op.execute("DELETE FROM external_reviews WHERE platform IN ('jagatreview', 'yangcanggih')")
    _swap("marketplace_prices", "ck_marketplace_price_source", OLD_SOURCES)
    _swap("external_reviews", "ck_external_review_platform", OLD_PLATFORMS)
