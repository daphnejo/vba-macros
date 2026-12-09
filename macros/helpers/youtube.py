"""
YouTube integration helpers.

Everything that talks to YouTube lives here so the models and views do not
depend on the external API. All network failures are handled gracefully: the
platform keeps working (durations are simply not shown) when the API key is
missing or the API is unreachable.
"""
import logging
import re
from datetime import timedelta

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

YOUTUBE_VIDEOS_API = "https://www.googleapis.com/youtube/v3/videos"
_VIDEO_ID_RE = re.compile(r"(?:v=|/shorts/|/embed/|youtu\.be/)([a-zA-Z0-9_-]{11})")
_ISO_DURATION_RE = re.compile(
    r"^P(?:(?P<days>\d+)D)?(?:T(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?)?$"
)
_CACHE_TTL_OK = 60 * 60 * 24      # durations rarely change
_CACHE_TTL_MISS = 60 * 15         # retry failed lookups after 15 minutes
_MISSING = "__missing__"


def extract_video_id(url: str | None) -> str | None:
    if not url:
        return None
    match = _VIDEO_ID_RE.search(url)
    return match.group(1) if match else None


def embed_url(url: str | None) -> str:
    """Return an embeddable URL (``/embed/<id>``) for a YouTube watch/shorts URL."""
    if not url:
        return ""
    video_id = extract_video_id(url)
    if video_id:
        return f"https://www.youtube.com/embed/{video_id}"
    return url


def thumbnail_url(url: str | None) -> str:
    video_id = extract_video_id(url)
    return f"https://img.youtube.com/vi/{video_id}/0.jpg" if video_id else ""


def parse_iso8601_duration(value: str) -> timedelta | None:
    """Parse a YouTube ISO-8601 duration such as ``PT1H2M3S``."""
    match = _ISO_DURATION_RE.match(value or "")
    if not match:
        return None
    parts = {name: int(num) for name, num in match.groupdict().items() if num}
    return timedelta(**parts)


def format_duration(duration: timedelta) -> str:
    total = int(duration.total_seconds())
    hours, remainder = divmod(total, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"


def get_video_duration(video_url: str | None, video_id: str | None = None) -> str | None:
    """
    Return a human readable duration (e.g. ``"4:13"``) or ``None`` if unknown.

    Results are cached. Returns ``None`` when no API key is configured.
    """
    video_id = video_id or extract_video_id(video_url)
    api_key = getattr(settings, "YOUTUBE_API_KEY", "")
    if not video_id or not api_key:
        return None

    cache_key = f"youtube:duration:{video_id}"
    cached = cache.get(cache_key)
    if cached is not None:
        return None if cached == _MISSING else cached

    result = None
    try:
        response = requests.get(
            YOUTUBE_VIDEOS_API,
            params={"part": "contentDetails", "id": video_id, "key": api_key},
            timeout=getattr(settings, "YOUTUBE_API_TIMEOUT", 5),
        )
        response.raise_for_status()
        items = response.json().get("items") or []
        if items:
            duration = parse_iso8601_duration(items[0]["contentDetails"]["duration"])
            result = format_duration(duration) if duration is not None else None
        else:
            logger.warning("YouTube video %s not found.", video_id)
    except (requests.RequestException, ValueError, KeyError) as exc:
        # Never log the request URL: it contains the API key.
        logger.warning("Could not fetch YouTube duration for %s: %s", video_id, type(exc).__name__)

    cache.set(cache_key, result or _MISSING, _CACHE_TTL_OK if result else _CACHE_TTL_MISS)
    return result
