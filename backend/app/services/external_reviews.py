"""
CompareBuy — External review validation (link-first, curated sources).

Pure helpers shared by the Pydantic schema, the seeder and the read path:
strict ``https://`` URL validation against an exact-match domain allow-list,
plus text sanitisation (HTML tags and control characters removed).
"""
import html
import re
from urllib.parse import urlparse

EXCERPT_MAX_LENGTH = 400
EXCERPT_MIN_LENGTH = 10

PLATFORMS = (
    "youtube", "reddit", "gsmarena", "x", "tokopedia", "shopee", "kaskus", "jagatreview", "yangcanggih",
)
SENTIMENTS = ("positive", "mixed", "negative")
LANGUAGES = ("id", "en")
VERIFIED_BY = ("api-check", "browser-check", "manual-curation")
SOURCE_TYPES = ("video_review", "editorial_review", "community_post", "user_comment")

# Exact hostname match only (no suffix matching), per CONTRACT.json allowed_domains.
ALLOWED_DOMAINS = (
    "youtube.com", "www.youtube.com", "youtu.be",
    "reddit.com", "www.reddit.com",
    "gsmarena.com", "www.gsmarena.com",
    "x.com", "www.x.com",
    "tokopedia.com", "www.tokopedia.com",
    "shopee.co.id",
    "kaskus.co.id", "www.kaskus.co.id",
    "jagatreview.com", "www.jagatreview.com",
    "yangcanggih.com", "www.yangcanggih.com",
)

# A link must also belong to the platform it claims to come from.
PLATFORM_DOMAINS = {
    "youtube": ("youtube.com", "www.youtube.com", "youtu.be"),
    "reddit": ("reddit.com", "www.reddit.com"),
    "gsmarena": ("gsmarena.com", "www.gsmarena.com"),
    "x": ("x.com", "www.x.com"),
    "tokopedia": ("tokopedia.com", "www.tokopedia.com"),
    "shopee": ("shopee.co.id",),
    "kaskus": ("kaskus.co.id", "www.kaskus.co.id"),
    "jagatreview": ("jagatreview.com", "www.jagatreview.com"),
    "yangcanggih": ("yangcanggih.com", "www.yangcanggih.com"),
}

_TAG_RE = re.compile(r"<[^>]*>")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f​-‏ -‮⁦-⁩﻿]")
_URL_FORBIDDEN_RE = re.compile(r"[\s\x00-\x1f\x7f-\x9f\\<>\"'`]")


def sanitize_text(value: str) -> str:
    """Remove HTML tags and control characters, then collapse whitespace."""
    text = html.unescape(str(value))
    # Strip tags twice: unescaping can reveal tags that were entity-encoded.
    text = _TAG_RE.sub("", _TAG_RE.sub("", text))
    text = _CONTROL_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def is_safe_source_url(url: object, platform: str | None = None) -> bool:
    """True only for plain https URLs whose hostname exactly matches the allow-list."""
    if not isinstance(url, str) or not url or len(url) > 512:
        return False
    if _URL_FORBIDDEN_RE.search(url):
        return False
    try:
        parsed = urlparse(url)
        port = parsed.port
    except ValueError:
        return False
    if parsed.scheme != "https" or not parsed.hostname:
        return False
    if parsed.username is not None or parsed.password is not None or port is not None:
        return False
    host = parsed.hostname.lower()
    if host not in ALLOWED_DOMAINS:
        return False
    if platform is not None:
        return host in PLATFORM_DOMAINS.get(platform, ())
    return True
