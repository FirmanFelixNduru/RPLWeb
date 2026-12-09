"""
Sync real-time review feeds (YouTube Atom + tech RSS) into `external_reviews`.

Usage (from the backend folder):  python scripts/sync_realtime_feeds.py

Reads DATABASE_URL from the environment. Without it the script prints a notice and exits 0, so the
scheduled workflow never fails just because the secret has not been configured yet. It never prints
connection strings or other secrets.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def main() -> int:
    from app.core import db as core_db

    if core_db.SessionLocal is None:
        print("[SYNC] DATABASE_URL is not configured or unreachable; nothing to do.")
        return 0

    from app.entities import Brand, Product
    from app.services import feed_sync

    session = core_db.SessionLocal()
    try:
        rows = session.query(Product.id, Product.name, Brand.name).join(Brand, Brand.id == Product.brand_id).all()
        products = [feed_sync.CatalogProduct(id=r[0], name=r[1], brand=r[2]) for r in rows]
        with feed_sync.make_client() as client:
            stats = feed_sync.sync_feeds(session, products, client)
        session.commit()
        print(f"[SYNC] products={len(products)} {stats}")
        return 0
    except Exception as exc:
        session.rollback()
        print(f"[SYNC] failed: {type(exc).__name__}")
        return 1
    finally:
        session.close()


if __name__ == "__main__":
    sys.exit(main())
