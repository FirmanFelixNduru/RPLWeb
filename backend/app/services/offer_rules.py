"""
CompareBuy — offer hygiene rules shared by the providers, the response builder and snapshot reads.

Pure functions: canonical marketplace names, local-merchant and listing-title filters, base-configuration
matching, a price band around the catalog price, and one-offer-per-marketplace deduplication.
"""
import re
from typing import Optional
from urllib.parse import urlparse

from app.schemas import MarketplacePrice, MarketplacePriceSource

MIN_PRICE_RATIO = 0.72  # below: used goods, accessories, down payments or a lower variant
MAX_PRICE_RATIO = 1.35  # above: higher variant, bundle or extreme markup

_ALIASES = {
    "Shopee": ("shopee", "shopeeindonesia", "shopeemall"),
    "Tokopedia": ("tokopedia", "tokopediaindonesia"),
    "Lazada": ("lazada", "lazadaindonesia", "lazmall"),
    "Blibli": ("blibli",),
    "Bukalapak": ("bukalapak",),
    "Eraspace": ("eraspace", "erafone"),
    "iBox": ("ibox",),
    "Digimap": ("digimap",),
    "Bhinneka": ("bhinneka",),
    "Samsung Indonesia": ("samsung", "samsungindonesia"),
    "Xiaomi Indonesia": ("mi", "xiaomi", "xiaomiindonesia"),
}
_CANONICAL = {alias: name for name, aliases in _ALIASES.items() for alias in aliases}

_FOREIGN = (
    "ebay", "amazon", "aliexpress", "stockx", "walmart", "bestbuy", "newegg", "backmarket",
    "swappa", "mercari", "rakuten", "etsy", "target", "costco", "dhgate",
)

_NEGATIVE_TERMS = (
    "second", "seken", "bekas", "preloved", "used", "refurbished", "ex inter", "ex-inter", "minus", "lecet",
    "batangan", "unit only", "case", "casing", "softcase", "hardcase", "cover", "tempered", "screen protector",
    "charger", "adapter", "kabel", "cable", "strap", "band", "dummy", "box only", "dus", "photography kit",
    "keyboard only", "stylus only", "pen only", "earbuds tip", "eartips",
)


def _compact(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.casefold())


def canonical_marketplace(name: str) -> str:
    """One spelling per marketplace: "shopee.co.id", "Shopee Mall" and "Shopee - toko" are all "Shopee"."""
    raw = " ".join((name or "").split())
    head = raw.split(" - ")[0].strip()
    base = re.sub(r"^(https?://)?(www\.)?", "", head, flags=re.I).rstrip("/")
    base = re.sub(r"(\.co\.id|\.com\.id|\.com|\.id|\.net)$", "", base, flags=re.I)
    known = _CANONICAL.get(_compact(base))
    if known:
        return known
    if not base:
        return raw
    return base.title() if base == base.lower() else base


def marketplace_key(name: str) -> str:
    return _compact(canonical_marketplace(name))


def is_foreign_merchant(name: str, url: str = "") -> bool:
    if _compact(name).startswith(_FOREIGN):
        return True
    host = (urlparse(str(url)).hostname or "").casefold()
    return any(label in _FOREIGN for label in host.split("."))


def has_negative_term(title: str, product_name: str, category: str = "") -> bool:
    """True for used goods, accessories and parts. Terms that belong to the product itself are ignored."""
    text = " ".join(title.casefold().split())
    if category == "tws":
        text = re.sub(r"\b(wireless |magsafe |usb-c |type-c )?charging case\b|\bmagsafe case\b", " ", text)
    if category == "smartwatch":
        text = re.sub(r"\b(sport|silicone|leather|fluoroelastomer) (band|strap)\b", " ", text)
        text = re.sub(r"\b(alumini?um|titanium|stainless steel|ceramic) case\b", " ", text)  # the watch body
    own = product_name.casefold()
    for term in _NEGATIVE_TERMS:
        pattern = rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])"
        if re.search(pattern, text) and not re.search(pattern, own):
            return True
    return False


def _storage_values(text: str) -> set[int]:
    """Storage capacities (in GB, 64 and up) named in a text, including the "12/512" shorthand."""
    low = text.casefold()
    values = {int(n) * (1024 if unit == "tb" else 1) for n, unit in re.findall(r"(\d+)\s*(gb|tb)\b", low)}
    for _, size in re.findall(r"\b(4|6|8|12|16|24)\s*/\s*(64|128|256|512|1024)\b", low):
        values.add(int(size))
    return {v for v in values if v >= 64}


def _mm_values(text: str) -> set[int]:
    return {int(float(v.replace(",", "."))) for v in re.findall(r"(\d{2}(?:[.,]\d)?)\s*mm\b", text.casefold())}


def _inch_values(text: str) -> set[int]:
    pattern = r"(\d{1,2}(?:[.,]\d)?)\s*-?\s*(?:inch|inci|\")"
    return {int(float(v.replace(",", "."))) for v in re.findall(pattern, text.casefold())}


def base_storage_gb(product) -> Optional[int]:
    values = _storage_values(product.specs.base_configuration or "")
    return max(values) if values else None


def configuration_conflicts(title: str, product) -> bool:
    """True when the listing explicitly names a storage capacity or size other than the base configuration."""
    storage = base_storage_gb(product)
    named = _storage_values(title)
    if storage and named and storage not in named:
        return True
    if product.category.value == "smartwatch":
        sizes, named_sizes = _mm_values(product.specs.base_configuration or ""), _mm_values(title)
        if sizes and named_sizes and not sizes & named_sizes:
            return True
    inches, named_inches = _inch_values(product.name), _inch_values(title)
    return bool(inches and named_inches and not inches & named_inches)


def price_in_band(price: int, catalog_price: int) -> bool:
    return catalog_price <= 0 or MIN_PRICE_RATIO * catalog_price <= price <= MAX_PRICE_RATIO * catalog_price


def catalog_product(product_id: str):
    from app.data.fallback_catalog import get_product_by_id

    return get_product_by_id(product_id)


def clean_live_offers(
    product_id: str, offers: list[MarketplacePrice], *, guard_scraped: bool = False
) -> list[MarketplacePrice]:
    """Live offers only: local merchants, inside the price band, cheapest one per canonical marketplace.

    The price band always applies to provider offers; `guard_scraped` (used for stored snapshots) extends it
    to rows written by the HTML scraper.
    """
    product = catalog_product(product_id)
    best: dict[str, MarketplacePrice] = {}
    for offer in offers:
        if offer.source == MarketplacePriceSource.FALLBACK:
            continue
        if is_foreign_merchant(offer.marketplace, str(offer.url)):
            continue
        guarded = guard_scraped or offer.source != MarketplacePriceSource.SCRAPED
        if guarded and product is not None and not price_in_band(offer.price, product.price):
            continue
        name = canonical_marketplace(offer.marketplace)
        key = marketplace_key(name)
        if key not in best or offer.price < best[key].price:
            # A seller that is only the marketplace spelled differently ("Shopee.Co.Id") is normalised too.
            seller = name if marketplace_key(offer.seller) == key else offer.seller
            best[key] = offer.model_copy(update={"marketplace": name, "seller": seller})
    return sorted(best.values(), key=lambda o: o.price)
