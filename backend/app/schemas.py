"""
CompareBuy Backend — Pydantic Models & Schemas
"""
from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator
from datetime import date
from typing import Literal, Optional
from enum import Enum

from app.services import external_reviews as ext_reviews


# ──────────────────────────────────────────────
# Enums
# ──────────────────────────────────────────────
class ProductCategory(str, Enum):
    SMARTPHONE = "smartphone"
    LAPTOP = "laptop"
    TABLET = "tablet"
    TWS = "tws"
    SMARTWATCH = "smartwatch"


class UsageScenario(str, Enum):
    GAMING = "gaming"
    PRODUCTIVITY = "productivity"
    PHOTOGRAPHY = "photography"
    SOCIAL_MEDIA = "social_media"
    CONTENT_CREATION = "content_creation"
    BUSINESS = "business"
    STUDENT = "student"
    FITNESS = "fitness"
    MULTIMEDIA = "multimedia"
    CASUAL = "casual"


class MarketplacePriceSource(str, Enum):
    SCRAPED = "scraped"
    FALLBACK = "fallback"
    SERPAPI = "serpapi"
    BRAND_JSONLD = "brand_jsonld"


# ──────────────────────────────────────────────
# Product Models
# ──────────────────────────────────────────────
class WarrantyInfo(BaseModel):
    duration_months: int = Field(..., ge=0, description="Baseline catalog warranty duration in months")
    coverage: str = Field(..., description="Comprehensive warranty coverage summary")
    claim_ease: int = Field(..., ge=1, le=10, description="Ease of claim 1-10")
    official_service_centers: int = Field(default=0, ge=0, description="Number of service centers")
    score: float = Field(default=0.0, ge=0, le=100, description="Computed warranty index 0-100")

    # Structured fields for Revision 6 (strictly Optional / Nullable)
    parts_warranty_months: Optional[int] = Field(default=None, ge=0, description="Specific spare parts warranty in months")
    labor_warranty_months: Optional[int] = Field(default=None, ge=0, description="Specific repair labor warranty in months")
    warranty_type: Optional[str] = Field(default=None, description="Warranty type classification")
    battery_warranty_months: Optional[int] = Field(default=None, ge=0, description="Specific battery warranty in months")
    charger_warranty_months: Optional[int] = Field(default=None, ge=0, description="Specific charger warranty in months")
    service_type: Optional[str] = Field(default=None, description="Service delivery: On-site, Carry-in, Kirim ke Distributor, Belum Terverifikasi")
    warranty_source_url: Optional[str] = Field(default=None, description="Direct URL of official terms")
    verification_status: Optional[str] = Field(default=None, description="Verification status of the warranty claim")

    @field_validator("coverage")
    @classmethod
    def validate_coverage_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("coverage tidak boleh kosong atau hanya berisi spasi.")
        return v

    @field_validator("warranty_type", "service_type", "verification_status", "warranty_source_url")
    @classmethod
    def validate_string_fields(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.strip():
            raise ValueError("Field tidak boleh hanya berisi spasi.")
        return v


class ReviewSentiment(BaseModel):
    overall_score: float = Field(..., ge=0, le=5, description="Overall rating 0-5")
    total_reviews: int = Field(default=0, ge=0)
    pros: list[str] = Field(default_factory=list)
    cons: list[str] = Field(default_factory=list)
    summary: str = Field(default="")

    @field_validator("pros", "cons")
    @classmethod
    def validate_items_not_blank(cls, v: list[str]) -> list[str]:
        if any(not item.strip() for item in v):
            raise ValueError("Elemen pros/cons tidak boleh kosong atau hanya berisi spasi.")
        return v


class MarketplacePrice(BaseModel):
    marketplace: str
    price: int = Field(..., gt=0)
    url: HttpUrl
    seller: str = ""
    available: bool = True
    source: MarketplacePriceSource = Field(default=MarketplacePriceSource.FALLBACK)
    captured_at: Optional[str] = Field(default=None, description="ISO timestamp")
    target_configuration: Optional[str] = Field(default=None, description="Configuration targeted by this offer/fallback")


class ProductSpecs(BaseModel):
    """Flexible spec container — keys vary by category."""
    display: Optional[str] = None
    processor: Optional[str] = None
    ram: Optional[str] = None
    storage: Optional[str] = None
    battery: Optional[str] = None
    camera: Optional[str] = None
    os: Optional[str] = None
    weight: Optional[str] = None
    connectivity: Optional[str] = None
    screen_size: Optional[str] = None
    refresh_rate: Optional[str] = None
    resolution: Optional[str] = None
    gpu: Optional[str] = None
    water_resistance: Optional[str] = None
    driver_size: Optional[str] = None
    anc: Optional[str] = None
    codec: Optional[str] = None
    sensors: Optional[str] = None
    build_material: Optional[str] = None
    special_features: Optional[str] = None
    ports: Optional[str] = None
    charging: Optional[str] = None
    base_configuration: Optional[str] = None
    variants_note: Optional[str] = None


class Product(BaseModel):
    id: str
    name: str
    brand: str
    category: ProductCategory
    price: int = Field(..., description="Base MSRP price in IDR")
    image: str = Field(default="")
    image_url: Optional[str] = Field(default=None)
    description: str = Field(default="")
    specs: ProductSpecs
    review_sentiment: ReviewSentiment
    warranty: WarrantyInfo
    marketplace_links: dict[str, str] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    release_year: int = Field(default=2024)

    @model_validator(mode="after")
    def sync_image_fields(self):
        if not self.image_url and self.image:
            self.image_url = self.image
        elif not self.image and self.image_url:
            self.image = self.image_url
        return self

    # Numeric performance scores (0-100) used by scoring engine
    score_performance: int = Field(default=50, ge=0, le=100)
    score_camera: int = Field(default=50, ge=0, le=100)
    score_battery: int = Field(default=50, ge=0, le=100)
    score_display: int = Field(default=50, ge=0, le=100)
    score_build_quality: int = Field(default=50, ge=0, le=100)
    score_value: int = Field(default=50, ge=0, le=100)
    score_audio: int = Field(default=50, ge=0, le=100)
    score_software: int = Field(default=50, ge=0, le=100)


# ──────────────────────────────────────────────
# Wizard / Scoring Models
# ──────────────────────────────────────────────
class WizardInput(BaseModel):
    category: ProductCategory
    budget_min: int = Field(..., ge=0)
    budget_max: int = Field(..., ge=0)
    scenarios: list[UsageScenario] = Field(default_factory=list)
    priorities: dict[str, int] = Field(
        default_factory=dict,
        description="Priority weights: performance, camera, battery, display, build_quality, value, audio, software (1-5)"
    )

    @model_validator(mode="after")
    def validate_budget_and_priorities(self):
        if self.budget_max < self.budget_min:
            raise ValueError("budget_max harus sama dengan atau lebih besar dari budget_min.")

        valid_dimensions = {
            "performance", "camera", "battery", "display",
            "build_quality", "value", "audio", "software",
        }
        unknown_dimensions = set(self.priorities) - valid_dimensions
        if unknown_dimensions:
            raise ValueError(f"Dimensi prioritas tidak dikenal: {', '.join(sorted(unknown_dimensions))}.")
        if any(not 1 <= priority <= 5 for priority in self.priorities.values()):
            raise ValueError("Setiap bobot prioritas harus berada pada rentang 1 sampai 5.")
        return self


class ScoreBreakdown(BaseModel):
    dimension: str
    weight: float
    raw_score: int
    weighted_score: float


class ScoredProduct(BaseModel):
    product: Product
    total_score: float
    rank: int
    score_breakdown: list[ScoreBreakdown]
    why_this_product: str
    budget_fit: str  # "within", "below", "above"


class ScoringResponse(BaseModel):
    results: list[ScoredProduct]
    total_products_evaluated: int
    wizard_input: WizardInput


# ──────────────────────────────────────────────
# Comparison Models
# ──────────────────────────────────────────────
class CompareRequest(BaseModel):
    product_ids: list[str] = Field(..., min_length=2, max_length=4)

    @field_validator("product_ids")
    @classmethod
    def validate_distinct_ids(cls, v: list[str]) -> list[str]:
        if len(set(v)) != len(v):
            raise ValueError("ID produk perbandingan harus unik (distinct), tidak boleh ada produk duplikat.")
        return v


class SpecHighlight(BaseModel):
    spec_name: str
    values: dict[str, str]  # product_id → value
    best_product_id: str = ""
    best_product_ids: list[str] = Field(default_factory=list)
    is_tie: bool = False


class SectorWinSummary(BaseModel):
    product_id: str
    product_name: str
    win_count: int
    winning_sectors: list[str] = Field(default_factory=list)
    tied_sectors: list[str] = Field(default_factory=list)
    solo_wins: int = 0
    shared_wins: int = 0


CompareMode = Literal["higher_better", "lower_better", "identity", "boolean", "info"]
RowCompareStatus = Literal["winner", "tie", "same", "info"]


class AtomicSpecCell(BaseModel):
    display_value: str
    sub_label: Optional[str] = None
    delta_text: Optional[str] = None  # only on winner cells
    is_winner: bool = False
    is_equivalent: bool = False  # row status is "tie" or "same"


class AtomicSpecRow(BaseModel):
    key: str
    label: str
    compare_mode: CompareMode
    status: RowCompareStatus
    winner_ids: list[str] = Field(default_factory=list)
    is_different: bool = True
    cells: dict[str, AtomicSpecCell]


class SpecSection(BaseModel):
    id: str
    title: str
    icon: str
    diff_count: int = 0
    rows: list[AtomicSpecRow] = Field(default_factory=list)


class AdvantagePoint(BaseModel):
    section_id: str
    spec_key: str
    headline: str
    delta_badge: Optional[str] = None
    priority_score: float = 0.0


class ProductAdvantages(BaseModel):
    product_id: str
    product_name: str
    advantages: list[AdvantagePoint] = Field(default_factory=list)


class SectorScoreRow(BaseModel):
    dimension: str
    label: str
    applicable: bool = True
    scores: dict[str, Optional[int]]
    winner_ids: list[str] = Field(default_factory=list)
    is_tie: bool = False
    delta: int = 0


class CompareResponse(BaseModel):
    products: list[Product]
    highlights: list[SpecHighlight]
    is_same_category: bool = True
    category: Optional[str] = None
    win_summary: list[SectorWinSummary] = Field(default_factory=list)
    tied_sectors_summary: list[str] = Field(default_factory=list)
    # Additive fields (older clients ignore them)
    spec_sections: list[SpecSection] = Field(default_factory=list)
    key_differences: list[ProductAdvantages] = Field(default_factory=list)
    sector_comparison: list[SectorScoreRow] = Field(default_factory=list)


# ──────────────────────────────────────────────
# Catalog Query Models
# ──────────────────────────────────────────────
class CatalogResponse(BaseModel):
    products: list[Product]
    total: int
    page: int
    per_page: int


# ──────────────────────────────────────────────
# Price Scraping Models
# ──────────────────────────────────────────────
class PriceResponse(BaseModel):
    product_id: str
    product_name: str
    prices: list[MarketplacePrice]
    last_updated: str


# ──────────────────────────────────────────────
# External reviews (curated, link-first)
# ──────────────────────────────────────────────
ExternalPlatform = Literal[
    "youtube", "reddit", "gsmarena", "x", "tokopedia", "shopee", "kaskus", "jagatreview", "yangcanggih"
]
ExternalSourceType = Literal["video_review", "editorial_review", "community_post", "user_comment"]


class ExternalReview(BaseModel):
    """Validated external review. Text is sanitised and the link must be an allow-listed https URL."""
    id: str = Field(..., max_length=64, pattern=r"^rev-[a-z0-9-]+$")
    product_id: str = Field(..., min_length=1, max_length=50)
    platform: ExternalPlatform
    author: str = Field(..., min_length=1, max_length=120)
    title: Optional[str] = Field(default=None, max_length=240)
    excerpt: str = Field(..., min_length=ext_reviews.EXCERPT_MIN_LENGTH, max_length=ext_reviews.EXCERPT_MAX_LENGTH)
    sentiment: Optional[Literal["positive", "mixed", "negative"]] = None
    language: Literal["id", "en"]
    published_at: date
    source_url: str = Field(..., max_length=512)
    captured_at: date
    verified_by: Literal["api-check", "browser-check", "manual-curation"]
    source_type: ExternalSourceType

    @field_validator("author", "title", "excerpt", mode="before")
    @classmethod
    def sanitize_text_fields(cls, v):
        if v is None:
            return v
        if not isinstance(v, str):
            raise ValueError("Harus berupa teks.")
        return ext_reviews.sanitize_text(v)

    @model_validator(mode="after")
    def validate_source(self) -> "ExternalReview":
        if not ext_reviews.is_safe_source_url(self.source_url, self.platform):
            raise ValueError(
                "source_url harus https:// dengan hostname persis di daftar domain platform yang sama."
            )
        if self.title == "":
            self.title = None
        return self
