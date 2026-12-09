"""
Pre-warm live price snapshots (`marketplace_prices`) for every catalog product.

Usage (from the backend folder):  python scripts/sync_realtime_prices.py [--force]

Uses the free brand JSON-LD provider and, when SERPAPI_API_KEY is set, SerpAPI within the monthly budget.
Products whose snapshot is still fresh (PRICE_SNAPSHOT_TTL_HOURS) are skipped unless --force is given.
Without DATABASE_URL the script prints a notice and exits 0. It never prints keys or connection strings.
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


async def _run(force: bool) -> int:
    from app.core import db as core_db
    from app.entities import Product
    from app.services import price_providers, price_snapshot

    session = core_db.SessionLocal()
    try:
        products = [(r[0], r[1]) for r in session.query(Product.id, Product.name).order_by(Product.id).all()]
    finally:
        session.close()
    try:
        stats = await price_snapshot.prewarm(products, force=force)
    finally:
        await price_snapshot.aclose()
    print(f"[PRICES] products={len(products)} serpapi_configured={price_providers.get_serpapi_key() is not None} {stats}")
    return 1 if stats["failed"] and not stats["refreshed"] and not stats["fresh"] else 0


def main(argv: list[str] | None = None) -> int:
    from app.core import db as core_db

    if core_db.SessionLocal is None:
        print("[PRICES] DATABASE_URL is not configured or unreachable; nothing to do.")
        return 0
    try:
        return asyncio.run(_run("--force" in (argv if argv is not None else sys.argv[1:])))
    except Exception as exc:
        print(f"[PRICES] failed: {type(exc).__name__}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
