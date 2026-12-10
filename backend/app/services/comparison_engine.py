"""
CompareBuy — Atomic comparison engine (NanoReview / Versus style).

Pure, deterministic runtime parsing of the free-text `Product.specs` fields into atomic rows grouped by
section, plus "key differences" and side-by-side sector scores. No database or schema migration, no LLM.

Rules: one row per attribute; a winner is only declared when every product has a comparable value; equal
values are "tie"/"same"; descriptive text is never mined for arbitrary numbers.
"""
import re
from dataclasses import dataclass
from typing import Callable, Optional

from app.schemas import (
    AdvantagePoint, AtomicSpecCell, AtomicSpecRow, Product, ProductAdvantages, SectorScoreRow, SpecSection,
)

MISSING = "—"


@dataclass
class Value:
    display: str
    number: Optional[float] = None
    key: Optional[str] = None  # canonical identity used for "same"
    sub: Optional[str] = None


# ── Helpers ────────────────────────────────────────────────────────────────
def _spec(product: Product, name: str) -> str:
    value = getattr(product.specs, name, None)
    return "" if not value or value in ("N/A", MISSING, "-") else str(value).strip()


def _fmt(number: float) -> str:
    return f"{round(number, 2):g}"


def _split_parens(text: str) -> tuple[str, Optional[str]]:
    notes = re.findall(r"\(([^()]*)\)", text)
    core = " ".join(re.sub(r"\([^()]*\)", " ", text).split()).strip(" ,;")
    return core, ", ".join(n.strip() for n in notes if n.strip()) or None


def _identity(text: str, *, strip_vendor: bool = False) -> Optional[Value]:
    if not text:
        return None
    core, sub = _split_parens(text)
    key = " ".join(core.lower().replace("–", "-").replace("—", "-").split())
    if strip_vendor:  # "for Galaxy" stays in the key on purpose: it is a different chip variant
        key = re.sub(r"^(qualcomm|samsung|mediatek|huawei)\s+", "", key)
    return Value(core, key=key, sub=sub)


def _number(text: str, pattern: str, unit: str, scale: float = 1.0, sub: Optional[str] = None) -> Optional[Value]:
    match = re.search(pattern, text, re.I)
    if not match:
        return None
    number = float(match.group(1)) * scale
    return Value(f"{_fmt(number)} {unit}", number=number, sub=sub)


def _text(product: Product, name: str) -> Optional[Value]:
    raw = _spec(product, name)
    return Value(raw, key=" ".join(raw.lower().split())) if raw else None


# ── Display ────────────────────────────────────────────────────────────────
def _screen_inch(p: Product) -> Optional[Value]:
    pattern = r"(\d+(?:\.\d+)?)\s*(?:\"|inch|inci)"
    match = re.search(pattern, _spec(p, "screen_size"), re.I) or re.match(r"\s*" + pattern, _spec(p, "display"), re.I)
    if not match:
        return None
    number = float(match.group(1))
    return Value(f'{_fmt(number)}"', number=number)


def _case_mm(p: Product) -> Optional[Value]:
    for source in (_spec(p, "screen_size"), _spec(p, "base_configuration")):
        match = re.search(r"(\d+(?:\.\d+)?)\s*mm", source, re.I)
        if match:
            return Value(f"{_fmt(float(match.group(1)))} mm", number=float(match.group(1)))
    return None


def _panel(p: Product) -> Optional[Value]:
    text = re.sub(r"^\s*\d+(?:\.\d+)?\s*(?:\"|inch)\s*", "", _spec(p, "display"), flags=re.I)
    text = text.split(",")[0].split(" / ")[0]
    text = re.sub(r"\b\d+(?:\.\d+)?K\b", " ", text)
    value = _identity(text.strip())
    return value if value and value.display else None


def _resolution(p: Product) -> Optional[Value]:
    for source in (_spec(p, "resolution"), _spec(p, "display")):
        match = re.search(r"(\d{3,4})\s*[x×]\s*(\d{3,4})(?:\s*\(([^)]*)\))?", source)
        if match:
            width, height = int(match.group(1)), int(match.group(2))
            return Value(f"{width} × {height}", number=width * height, sub=match.group(3))
    return None


def _refresh(p: Product) -> Optional[Value]:
    raw = _spec(p, "refresh_rate")
    if not raw:
        found = re.search(r"(\d{2,3})\s*Hz", _spec(p, "display"), re.I)
        raw = found.group(0) if found else ""
    segments = raw.split(" / ")
    rates = [float(n) for n in re.findall(r"(\d+)\s*(?=Hz|-\s*\d+\s*Hz)", segments[0], re.I)]
    if not rates:
        return None
    number = max(rates)
    if len(segments) > 1:
        sub = "opsi " + " / ".join(segments[1:])
    else:
        sub = raw if raw.lower().replace(" ", "") != f"{_fmt(number)}hz" else None
    return Value(f"{_fmt(number)} Hz", number=number, sub=sub)


def _brightness(p: Product) -> Optional[Value]:
    found = [float(n) for n in re.findall(r"(\d{3,4})\s*nits", _spec(p, "display"), re.I)]
    return Value(f"{_fmt(max(found))} nits", number=max(found)) if found else None


# ── Performance ────────────────────────────────────────────────────────────
def _soc(p: Product) -> Optional[Value]:
    return _identity(_spec(p, "processor"), strip_vendor=True)


def _gpu(p: Product) -> Optional[Value]:
    return _identity(_spec(p, "gpu"), strip_vendor=True)


_RAM_IN_BASE = r"(\d+)\s*GB\s*(?:RAM|LPDDR\w*|DDR\w*|Unified(?: Memory)?)"


def _ram(p: Product) -> Optional[Value]:
    match = re.search(_RAM_IN_BASE, _spec(p, "base_configuration"), re.I) or re.search(
        r"(\d+)\s*GB", _spec(p, "ram").split("/")[0], re.I)
    if not match:
        return None
    kind = re.search(r"LPDDR\w*|\bDDR\d\w*|Unified Memory", _spec(p, "ram") + " " + _spec(p, "base_configuration"), re.I)
    number = float(match.group(1))
    return Value(f"{_fmt(number)} GB", number=number, sub=kind.group(0) if kind else None)


def _capacities(text: str) -> list[float]:
    return [float(n) * (1024 if unit.lower() == "tb" else 1)
            for n, unit in re.findall(r"(\d+(?:\.\d+)?)\s*(TB|GB)\b", text, re.I)]


def _storage(p: Product) -> Optional[Value]:
    sizes: list[float] = []
    if p.category.value != "smartwatch":
        base = re.sub(r"\d+\s*GB\s*GDDR\w*", " ", _spec(p, "base_configuration"), flags=re.I)
        base = re.sub(_RAM_IN_BASE, " ", base, flags=re.I)
        sizes = _capacities(base)
    if not sizes:
        sizes = _capacities(_spec(p, "storage").split("/")[0])[:1]
    if not sizes:
        return None
    number = max(sizes)
    kind = re.search(r"UFS\s*[\d.]+|NVMe|PCIe(?:\s*Gen)?\s*\d(?:\.\d)?|microSD",
                     _spec(p, "storage") + " " + _spec(p, "base_configuration"), re.I)
    display = f"{_fmt(number / 1024)} TB" if number >= 1024 else f"{_fmt(number)} GB"
    return Value(display, number=number, sub=kind.group(0) if kind else None)


# ── Battery and charging ───────────────────────────────────────────────────
def _battery_sub(p: Product) -> Optional[str]:
    return "Silicon-Carbon" if "silicon-carbon" in _spec(p, "battery").lower() else None


def _battery_mah(p: Product) -> Optional[Value]:
    return _number(_spec(p, "battery"), r"(\d{3,5})\s*mAh", "mAh", sub=_battery_sub(p))


def _battery_wh(p: Product) -> Optional[Value]:
    return _number(_spec(p, "battery"), r"(\d+(?:\.\d+)?)\s*Wh", "Wh")


def _battery_capacity(products: list[Product]) -> list[Optional[Value]]:
    """Tablets: compare in mAh when all have it, else in Wh when all have it, else show without a verdict."""
    for extractor in (_battery_mah, _battery_wh):
        values = [extractor(p) for p in products]
        if all(values):
            return values
    return [Value(_spec(p, "battery")) if _spec(p, "battery") else None for p in products]


def _laptop_hours(p: Product) -> Optional[Value]:
    return _number(_spec(p, "battery"), r"(?:up to|hingga)\s*(\d+(?:\.\d+)?)\s*(?:hours|jam)", "jam")


def _watch_hours(p: Product) -> Optional[Value]:
    match = re.search(r"(\d+(?:\.\d+)?)(?:\s*-\s*\d+(?:\.\d+)?)?\s*(days?|hari|hours?|jam|h\b)",
                      _spec(p, "battery"), re.I)
    if not match:
        return None
    number, unit = float(match.group(1)), match.group(2).lower()
    if unit.startswith("day") or unit == "hari":
        return Value(f"{_fmt(number)} hari", number=number * 24)
    return Value(f"{_fmt(number)} jam", number=number)


def _tws_anc_hours(p: Product) -> Optional[Value]:
    return _number(_spec(p, "battery"), r"(\d+(?:\.\d+)?)\s*(?:h|jam)\s*\(?\s*ANC\s*on", "jam")


def _tws_total_hours(p: Product) -> Optional[Value]:
    found = re.findall(r"(\d+(?:\.\d+)?)\s*(?:h|jam)\s*(?:\(case\)|total)", _spec(p, "battery"), re.I)
    if not found:
        return None
    number = max(float(n) for n in found)
    return Value(f"{_fmt(number)} jam", number=number)


def _charging_segments(p: Product) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {"wired": [], "wireless": [], "reverse": []}
    for segment in re.split(r"[,;]", _spec(p, "charging")):
        low = segment.lower()
        if "reverse" in low or "battery share" in low:
            groups["reverse"].append(segment)
        elif re.search(r"wireless|magsafe|\bqi", low):
            groups["wireless"].append(segment)
        else:
            groups["wired"].append(segment)
    return groups


def _watts(segments: list[str]) -> list[float]:
    return [float(n) for s in segments for n in re.findall(r"(\d+(?:\.\d+)?)\s*W\b", s)]


def _wired_w(p: Product) -> Optional[Value]:
    found = _watts(_charging_segments(p)["wired"])
    return Value(f"{_fmt(max(found))}W", number=max(found)) if found else None


def _optional_power(p: Product, group: str) -> Optional[Value]:
    """Wireless/reverse charging: a missing feature is a real 0 W, an unrated one is "Ada"."""
    if not _spec(p, "charging"):
        return None
    segments = _charging_segments(p)[group]
    if not segments:
        return Value("Tidak ada", number=0)
    found = _watts(segments)
    return Value(f"{_fmt(max(found))}W", number=max(found)) if found else Value("Ada")


def _wireless_w(p: Product) -> Optional[Value]:
    return _optional_power(p, "wireless")


def _reverse_w(p: Product) -> Optional[Value]:
    return _optional_power(p, "reverse")


def _adapter_w(p: Product) -> Optional[Value]:
    found = _watts([_spec(p, "charging")])
    return Value(f"{_fmt(found[0])}W", number=found[0]) if found else None


def _usb_pd_w(p: Product) -> Optional[Value]:
    segments = [s for s in re.split(r"[,;]", _spec(p, "charging")) if re.search(r"power delivery|usb-c pd", s, re.I)]
    found = _watts(segments)
    return Value(f"{_fmt(max(found))}W", number=max(found)) if found else None


# ── Camera, audio ──────────────────────────────────────────────────────────
def _rear_cameras(p: Product) -> Optional[Value]:
    rear = re.split(r";?\s*Depan", _spec(p, "camera"))[0]
    count = len([part for part in rear.split("+") if re.search(r"\d\s*MP", part)])
    return Value(f"{count} lensa", number=count) if count else None


def _front_camera(p: Product) -> Optional[Value]:
    return _number(_spec(p, "camera"), r"Depan\s*(\d+)\s*MP", "MP")


def _driver_mm(p: Product) -> Optional[Value]:
    raw = _spec(p, "driver_size")
    found = [float(n) for n in re.findall(r"(\d+(?:\.\d+)?)\s*mm", raw, re.I)]
    if found:
        return Value(f"{_fmt(max(found))} mm", number=max(found))
    return Value(raw) if raw else None


def _wireless_case(p: Product) -> Optional[Value]:
    raw = _spec(p, "charging").lower()
    if not raw:
        return None
    yes = bool(re.search(r"wireless|magsafe|\bqi", raw)) and "tanpa wireless" not in raw
    return Value("Ya" if yes else "Tidak", number=int(yes))


def _multipoint(p: Product) -> Optional[Value]:
    raw = (_spec(p, "connectivity") + " " + _spec(p, "special_features")).lower()
    if not raw.strip():
        return None
    yes = bool(re.search(r"multipoint|dual-device|auto switch", raw))
    return Value("Ya" if yes else "Tidak", number=int(yes))


# ── Connectivity and design ────────────────────────────────────────────────
def _wifi(p: Product) -> Optional[Value]:
    match = re.search(r"Wi-?Fi(?:\s*(7|6E|6|5)\b)?", _spec(p, "connectivity"), re.I)
    if not match:
        return None
    generation = (match.group(1) or "").upper()
    tier = {"7": 70, "6E": 65, "6": 60, "5": 50}.get(generation)
    return Value(f"Wi-Fi {generation}".strip(), number=tier)


def _bluetooth(p: Product) -> Optional[Value]:
    match = re.search(r"Bluetooth(?:\s+(\d+\.\d+))?", _spec(p, "connectivity"), re.I)
    if not match:
        return None
    if not match.group(1):
        return Value("Bluetooth")
    return Value(f"Bluetooth {match.group(1)}", number=float(match.group(1)))


def _usb(p: Product) -> Optional[Value]:
    raw = _spec(p, "ports")
    for pattern, tier, label in (
        (r"thunderbolt\s*4|usb\s*4", 40, "USB4 / Thunderbolt 4"),
        (r"3\.[12]\s*gen\s*2|10\s*gbps", 32, "USB 3.2 Gen 2"),
        (r"3\.[12]\s*gen\s*1", 31, "USB 3.2 Gen 1"),
        (r"usb\s*2\.0|type-c\s*2\.0", 20, "USB 2.0"),
    ):
        if re.search(pattern, raw, re.I):
            return Value(label, number=tier, sub=raw)
    return Value(raw) if raw else None


def _weight(p: Product) -> Optional[Value]:
    raw = _spec(p, "weight")
    _, sub = _split_parens(raw)
    kg = re.search(r"(\d+(?:\.\d+)?)\s*kg", raw, re.I)
    if kg:
        return Value(f"{_fmt(float(kg.group(1)))} kg", number=float(kg.group(1)) * 1000, sub=sub)
    return _number(raw, r"(\d+(?:\.\d+)?)\s*g\b", "g", sub=sub)


def _earbud_weight(p: Product) -> Optional[Value]:
    return _number(_spec(p, "weight"), r"(\d+(?:\.\d+)?)\s*g\s*per earbud", "g")


def _case_weight(p: Product) -> Optional[Value]:
    return _number(_spec(p, "weight"), r"(\d+(?:\.\d+)?)\s*g\s*charging case", "g")


def water_resistance_tier(raw: str, category: str) -> Optional[int]:
    text = raw.upper()
    if category == "smartwatch":
        base = 100 if re.search(r"WR100|10\s*ATM", text) else 50 if re.search(r"WR50|5\s*ATM", text) else None
        if base is not None:
            bonus = (("EN13319", 10), ("IP69", 5), ("IP68", 4), ("IP6X", 2), ("MIL-STD-810H", 2))
            return base + sum(points for token, points in bonus if token in text)
    scores = [(0 if water == "X" else int(water)) * 10 + (0 if dust == "X" else int(dust))
              for dust, water in re.findall(r"IP([0-6X])([0-9X])", text)]
    return max(scores) if scores else None


def _water(p: Product) -> Optional[Value]:
    raw = _spec(p, "water_resistance")
    if not raw:
        return None
    core, sub = _split_parens(raw)
    return Value(core, number=water_resistance_tier(raw, p.category.value), sub=sub)


def _os(p: Product) -> Optional[Value]:
    raw = _spec(p, "os")
    if not raw:
        return None
    match = re.match(
        r"(Android(?:\s+\d+)?|iOS(?:\s+\d+)?|iPadOS(?:\s+\d+)?|Windows\s+\d+(?:\s+(?:Home|Pro))?|"
        r"macOS(?:\s+[A-Za-z]+)?|Wear\s+OS(?:\s+\d+)?|watchOS|HarmonyOS|Zepp\s+OS(?:\s+[\d.]+)?|Garmin\s+OS)",
        raw, re.I)
    if not match:
        return _identity(raw)
    base = " ".join(match.group(1).split())
    rest, notes = _split_parens(raw[match.end():])
    return Value(base, key=base.lower(), sub=notes or rest.strip(" +") or None)


# ── Row definitions ────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Attr:
    key: str
    label: str
    mode: str
    extract: Callable
    optional: bool = False  # hidden unless some product really has the feature
    per_group: bool = False  # the extractor receives all products at once


def A(key, label, mode, extract, **kwargs) -> Attr:
    return Attr(key, label, mode, extract, **kwargs)


def _field(name: str) -> Callable:
    return lambda p: _text(p, name)


_HIGH, _LOW, _ID, _BOOL, _INFO = "higher_better", "lower_better", "identity", "boolean", "info"

_SCREEN = A("screen_size_inch", "Ukuran Layar", _HIGH, _screen_inch)
_PANEL = A("panel_type", "Jenis Panel", _ID, _panel)
_RES = A("resolution_px", "Resolusi", _HIGH, _resolution)
_HZ = A("refresh_rate_hz", "Refresh Rate", _HIGH, _refresh)
_NITS = A("peak_brightness_nits", "Kecerahan Puncak", _HIGH, _brightness, optional=True)
_SOC = A("soc", "Chipset / SoC", _ID, _soc)
_GPU = A("gpu", "GPU", _ID, _gpu)
_RAM = A("ram_gb", "RAM (Dasar)", _HIGH, _ram)
_STORAGE = A("storage_gb", "Penyimpanan (Dasar)", _HIGH, _storage)
_WIRED = A("wired_charging_w", "Pengisian Kabel", _HIGH, _wired_w)
_WIFI = A("wifi_tier", "Standar Wi-Fi", _HIGH, _wifi)
_BT = A("bluetooth_version", "Versi Bluetooth", _HIGH, _bluetooth)
_WEIGHT = A("weight_g", "Bobot", _LOW, _weight)
_WATER = A("water_resistance_tier", "Tahan Air & Debu", _HIGH, _water)
_MATERIAL = A("build_material", "Material", _INFO, _field("build_material"))
_OS = A("os_base", "Sistem Operasi", _ID, _os)
_SPECIAL = A("special_features", "Fitur Unggulan", _INFO, _field("special_features"))
_PORTS = A("ports_detail", "Port I/O", _INFO, _field("ports"))
_SENSORS = A("sensors", "Sensor", _INFO, _field("sensors"))

SECTION_META = {
    "display": ("Layar", "monitor"),
    "performance": ("Performa & Memori", "cpu"),
    "battery": ("Baterai & Pengisian", "battery"),
    "camera": ("Kamera", "camera"),
    "audio": ("Audio & ANC", "volume"),
    "health": ("Kesehatan & Sensor", "activity"),
    "connectivity": ("Port & Konektivitas", "wifi"),
    "design": ("Desain & Lainnya", "smartphone"),
}

SCHEMAS: dict[str, list[tuple[str, list[Attr]]]] = {
    "smartphone": [
        ("display", [_SCREEN, _PANEL, _RES, _HZ, _NITS]),
        ("performance", [_SOC, _GPU, _RAM, _STORAGE]),
        ("battery", [
            A("battery_mah", "Kapasitas Baterai", _HIGH, _battery_mah), _WIRED,
            A("wireless_charging_w", "Pengisian Nirkabel", _HIGH, _wireless_w),
            A("reverse_charging_w", "Reverse Charging", _HIGH, _reverse_w, optional=True),
        ]),
        ("camera", [
            A("rear_camera_count", "Jumlah Lensa Belakang", _HIGH, _rear_cameras),
            A("camera_setup", "Konfigurasi Multi-Lensa", _INFO, _field("camera")),
            A("front_camera_mp", "Kamera Depan", _HIGH, _front_camera, optional=True),
        ]),
        ("design", [_WEIGHT, _WATER, _MATERIAL, _WIFI, _BT, A("usb_speed_tier", "Port USB", _HIGH, _usb),
                    _OS, _SPECIAL]),
    ],
    "laptop": [
        # Screen size is a portability trade-off on laptops, so it never wins.
        ("display", [A("screen_size_inch", "Ukuran Layar", _INFO, _screen_inch), _PANEL, _RES, _HZ]),
        ("performance", [A("soc", "Prosesor (CPU)", _ID, _soc), _GPU, _RAM,
                         A("storage_gb", "SSD (Dasar)", _HIGH, _storage)]),
        ("battery", [
            A("battery_wh", "Kapasitas Baterai", _HIGH, _battery_wh),
            A("battery_life_hours", "Klaim Daya Tahan", _HIGH, _laptop_hours, optional=True),
            A("adapter_charging_w", "Adaptor Daya Utama", _INFO, _adapter_w),
            A("usb_c_pd_w", "Dukungan USB-C PD", _HIGH, _usb_pd_w, optional=True),
        ]),
        ("connectivity", [_WIFI, _BT, _PORTS]),
        ("design", [_WEIGHT, _MATERIAL, A("webcam", "Webcam", _INFO, _field("camera"), optional=True), _OS, _SPECIAL]),
    ],
    "tablet": [
        ("display", [_SCREEN, _PANEL, _RES, _HZ]),
        ("performance", [_SOC, _GPU, _RAM, _STORAGE]),
        ("battery", [A("battery_capacity", "Kapasitas Baterai", _HIGH, _battery_capacity, per_group=True), _WIRED]),
        ("connectivity", [A("camera_setup", "Kamera", _INFO, _field("camera")), _WIFI, _BT, _PORTS]),
        ("design", [_WEIGHT, A("water_resistance_tier", "Tahan Air", _HIGH, _water, optional=True), _MATERIAL,
                    _OS, _SPECIAL]),
    ],
    "tws": [
        ("audio", [
            A("driver_size_mm", "Ukuran Driver", _HIGH, _driver_mm),
            A("driver_config", "Arsitektur Driver", _INFO, _field("driver_size")),
            A("anc_type", "Peredam Bising (ANC)", _INFO, _field("anc")),
            A("audio_codecs", "Codec Audio", _INFO, _field("codec")),
        ]),
        ("battery", [
            A("battery_anc_on_hours", "Daya Tahan Earbud (ANC On)", _HIGH, _tws_anc_hours),
            A("battery_total_case_hours", "Total Daya Tahan (+ Case)", _HIGH, _tws_total_hours),
            A("wireless_charging_support", "Wireless Charging Case", _BOOL, _wireless_case),
            A("charging_detail", "Detail Pengisian", _INFO, _field("charging")),
        ]),
        ("connectivity", [_BT, A("multipoint_support", "Koneksi Multipoint", _BOOL, _multipoint), _SENSORS]),
        ("design", [
            A("earbud_weight_g", "Bobot per Earbud", _LOW, _earbud_weight),
            A("case_weight_g", "Bobot Charging Case", _LOW, _case_weight, optional=True),
            _WATER, _MATERIAL, _SPECIAL,
        ]),
    ],
    "smartwatch": [
        ("display", [A("display_size_inch", "Ukuran Layar", _HIGH, _screen_inch),
                     A("case_size_mm", "Ukuran Bodi (Case)", _INFO, _case_mm), _PANEL, _RES, _NITS]),
        ("battery", [
            A("battery_life_hours", "Daya Tahan Baterai (Normal)", _HIGH, _watch_hours),
            A("charging_method", "Metode Pengisian", _INFO, _field("charging")),
        ]),
        ("health", [A("sensors", "Sensor Kesehatan & Olahraga", _INFO, _field("sensors")),
                    A("connectivity_detail", "GPS & Konektivitas", _INFO, _field("connectivity")), _BT]),
        ("performance", [A("soc", "Chipset", _ID, _soc, optional=True),
                         A("storage_gb", "Penyimpanan", _HIGH, _storage, optional=True), _OS]),
        ("design", [_WEIGHT, A("water_resistance_tier", "Ketahanan Air", _HIGH, _water), _MATERIAL, _SPECIAL]),
    ],
}

CROSS_CATEGORY_SCHEMA = [
    ("display", [_SCREEN, _PANEL, _RES, _HZ]),
    ("performance", [_SOC, _GPU, _RAM, _STORAGE]),
    ("battery", [A("battery", "Baterai", _INFO, _field("battery"))]),
    ("design", [_WEIGHT, _WIFI, _BT, _OS]),
]


# ── Evaluation ─────────────────────────────────────────────────────────────
def _delta(key: str, best: float, other: float) -> Optional[str]:
    diff = abs(best - other)
    if key in ("weight_g", "earbud_weight_g", "case_weight_g"):
        return f"Lebih ringan {_fmt(diff)}g"
    if key == "resolution_px":
        return f"+{diff / other * 100:.1f}% piksel" if other else None
    if key == "battery_life_hours" and diff >= 48:
        return f"+{_fmt(diff / 24)} hari"
    if key.endswith("_inch"):
        return f'+{_fmt(diff)}"'
    if key.endswith("_w"):
        return f"+{_fmt(diff)}W"
    fixed = {"wifi_tier": "Generasi lebih baru", "usb_speed_tier": "Lebih cepat",
             "water_resistance_tier": "Lebih tahan air", "bluetooth_version": "Versi lebih baru"}
    if key in fixed:
        return fixed[key]
    unit = {"refresh_rate_hz": "Hz", "peak_brightness_nits": "nits", "ram_gb": "GB", "storage_gb": "GB",
            "battery_mah": "mAh", "battery_wh": "Wh", "rear_camera_count": "lensa", "front_camera_mp": "MP",
            "driver_size_mm": "mm", "battery_life_hours": "jam", "battery_anc_on_hours": "jam",
            "battery_total_case_hours": "jam"}.get(key)
    if key == "battery_capacity":
        unit = "mAh" if best > 1000 else "Wh"
    return f"+{_fmt(diff)} {unit}" if unit else None


def _evaluate(attr: Attr, values: list[Optional[Value]], same_category: bool) -> tuple[str, list[int]]:
    """Return (status, winner indexes). A winner needs a comparable value from every product."""
    complete = all(v is not None for v in values)
    if attr.mode in (_ID, _INFO):
        keys = {v.key for v in values if v is not None}
        return ("same", []) if complete and len(keys) == 1 and None not in keys else ("info", [])
    if not complete:
        return "info", []
    if any(v.number is None for v in values):
        displays = {v.display.lower() for v in values}
        return ("same", []) if len(displays) == 1 else ("info", [])
    numbers = [v.number for v in values]
    if len(set(numbers)) == 1:
        return ("same" if attr.mode == _BOOL else "tie"), []
    if not same_category:
        return "info", []
    target = min(numbers) if attr.mode == _LOW else max(numbers)
    return "winner", [i for i, n in enumerate(numbers) if n == target]


def build_spec_sections(products: list[Product], category: Optional[str]) -> list[SpecSection]:
    same_category = category is not None
    sections: list[SpecSection] = []
    for section_id, attrs in SCHEMAS.get(category, CROSS_CATEGORY_SCHEMA):
        rows: list[AtomicSpecRow] = []
        for attr in attrs:
            values = attr.extract(products) if attr.per_group else [attr.extract(p) for p in products]
            if all(v is None or v.display == MISSING for v in values):
                continue
            if attr.optional and all(v is None or v.display == "Tidak ada" for v in values):
                continue
            status, winners = _evaluate(attr, values, same_category)
            equivalent = status in ("tie", "same")
            losers = [v.number for i, v in enumerate(values) if i not in winners and v and v.number is not None]
            cells = {}
            for i, (product, value) in enumerate(zip(products, values)):
                delta = None
                if i in winners and losers and attr.mode != _BOOL:
                    runner_up = min(losers) if attr.mode == _LOW else max(losers)
                    delta = _delta(attr.key, value.number, runner_up)
                cells[product.id] = AtomicSpecCell(
                    display_value=value.display if value else MISSING,
                    sub_label=value.sub if value else None,
                    delta_text=delta, is_winner=i in winners, is_equivalent=equivalent,
                )
            rows.append(AtomicSpecRow(
                key=attr.key, label=attr.label, compare_mode=attr.mode, status=status,
                winner_ids=[products[i].id for i in winners], is_different=not equivalent, cells=cells,
            ))
        if rows:
            title, icon = SECTION_META[section_id]
            sections.append(SpecSection(
                id=section_id, title=title, icon=icon,
                diff_count=sum(r.is_different for r in rows), rows=rows,
            ))
    return sections


SECTOR_LABELS = {
    "performance": "Performa", "camera": "Kamera", "battery": "Baterai", "display": "Layar",
    "build_quality": "Build Quality", "value": "Value for Money", "audio": "Audio",
    "software": "Software & Update",
}


def build_sector_comparison(
    products: list[Product], category: Optional[str], relevant: list[str]
) -> list[SectorScoreRow]:
    rows = []
    for dimension, label in SECTOR_LABELS.items():
        applicable = category is None or dimension in relevant
        scores = {p.id: (getattr(p, f"score_{dimension}") if applicable else None) for p in products}
        winners: list[str] = []
        delta = 0
        if category is not None and applicable and all(s is not None for s in scores.values()):
            ordered = sorted(scores.values(), reverse=True)
            winners = [pid for pid, score in scores.items() if score == ordered[0]]
            delta = 0 if len(winners) > 1 else ordered[0] - ordered[1]
        rows.append(SectorScoreRow(
            dimension=dimension, label=label, applicable=applicable, scores=scores,
            winner_ids=winners, is_tie=len(winners) > 1, delta=delta,
        ))
    return rows


# Price and warranty are deliberately left out of the advantages: their eligibility rules (verified source,
# comparable configuration, SKU status) live with the price and warranty rows of the comparison table.
_WEIGHTS = {
    "wired_charging_w": 1.0, "wireless_charging_w": 1.0, "battery_life_hours": 1.0, "battery_mah": 0.9,
    "battery_wh": 0.9, "battery_capacity": 0.9, "battery_total_case_hours": 0.95, "battery_anc_on_hours": 0.9,
    "ram_gb": 0.9, "storage_gb": 0.85, "refresh_rate_hz": 0.8, "water_resistance_tier": 0.7,
    "resolution_px": 0.6, "weight_g": 0.7, "earbud_weight_g": 0.7,
}


def _relative_gap(row: AtomicSpecRow, winner_id: str) -> float:
    def number(text: str) -> Optional[float]:
        match = re.search(r"\d+(?:\.\d+)?", text)
        return float(match.group(0)) if match else None

    best = number(row.cells[winner_id].display_value)
    others = [number(c.display_value) for c in row.cells.values() if not c.is_winner]
    others = [n for n in others if n is not None]
    if best is None or not others:
        return 0.5
    top = max(best, max(others))
    return min(1.0, abs(best - max(others)) / top) if top else 0.0


def build_key_differences(
    products: list[Product], sections: list[SpecSection], sectors: list[SectorScoreRow]
) -> list[ProductAdvantages]:
    result = []
    for product in products:
        candidates: list[AdvantagePoint] = []
        for section in sections:
            for row in section.rows:
                if row.status != "winner" or row.winner_ids != [product.id]:
                    continue
                mine = row.cells[product.id]
                theirs = " / ".join(c.display_value for pid, c in row.cells.items() if pid != product.id)
                candidates.append(AdvantagePoint(
                    section_id=section.id, spec_key=row.key,
                    headline=f"{row.label} lebih unggul ({mine.display_value} vs {theirs})",
                    delta_badge=mine.delta_text,
                    priority_score=round(_WEIGHTS.get(row.key, 0.5) * (0.3 + _relative_gap(row, product.id)) * 100, 1),
                ))
        for sector in sectors:
            if sector.winner_ids != [product.id] or sector.delta < 3:
                continue
            others = " / ".join(str(s) for pid, s in sector.scores.items() if pid != product.id)
            candidates.append(AdvantagePoint(
                section_id="scores", spec_key=f"score_{sector.dimension}",
                headline=f"Skor {sector.label} lebih tinggi ({sector.scores[product.id]} vs {others})",
                delta_badge=f"+{sector.delta} poin", priority_score=min(100.0, sector.delta * 6.0),
            ))

        candidates.sort(key=lambda c: (-c.priority_score, c.spec_key))
        chosen: list[AdvantagePoint] = []
        per_section: dict[str, int] = {}
        for point in candidates:  # at most two per section first, for variety
            if len(chosen) < 5 and per_section.get(point.section_id, 0) < 2:
                chosen.append(point)
                per_section[point.section_id] = per_section.get(point.section_id, 0) + 1
        for point in candidates:
            if len(chosen) >= 5:
                break
            if point not in chosen:
                chosen.append(point)
        result.append(ProductAdvantages(product_id=product.id, product_name=product.name, advantages=chosen))
    return result
