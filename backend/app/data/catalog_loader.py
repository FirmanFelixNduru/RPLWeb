"""
CompareBuy — Modular catalog loader.

Extra products live in `app/data/catalog_batches/*.json` (each file: `{"products": [...]}` or a bare list of
objects matching the `Product` schema). Files are loaded in name order and validated strictly, so a new
batch is a drop-in file: no Python changes. Curated reviews for new products go to
`app/data/external_reviews_seed.json`.
"""
import json
from pathlib import Path

from app.schemas import Product

BATCH_DIR = Path(__file__).resolve().parent / "catalog_batches"


def load_catalog_batches(directory: Path = BATCH_DIR) -> list[Product]:
    """Load and validate every batch file. Raises on invalid data or duplicate product ids."""
    products: list[Product] = []
    seen: set[str] = set()
    for path in sorted(Path(directory).glob("*.json")):
        with open(path, encoding="utf-8") as fh:
            raw = json.load(fh)
        items = raw["products"] if isinstance(raw, dict) else raw
        for item in items:
            product = Product(**item)
            if product.id in seen:
                raise ValueError(f"Duplicate product id {product.id!r} in {path.name}")
            seen.add(product.id)
            products.append(product)
    return products
