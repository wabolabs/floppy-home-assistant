"""Small, Home Assistant-independent helpers for Floppy data."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from urllib.parse import quote, urlsplit, urlunsplit

_DATE_ONLY_TIMES = {(0, 0), (7, 59), (11, 59), (23, 59)}


def normalize_url(value: Any) -> str:
    """Validate and normalize a Floppy base URL.

    Only absolute HTTP(S) URLs without embedded credentials, query strings or
    fragments are accepted. This keeps the stored base URL predictable and
    avoids leaking credentials through diagnostics or the calendar.
    """
    raw = str(value or "").strip()
    if not raw:
        raise ValueError("URL is required")
    parts = urlsplit(raw)
    if parts.scheme not in ("http", "https"):
        raise ValueError("URL must use http or https")
    if not parts.hostname:
        raise ValueError("URL must include a hostname")
    if parts.username or parts.password:
        raise ValueError("URL must not include credentials")
    if parts.query or parts.fragment:
        raise ValueError("URL must not include a query or fragment")
    path = parts.path.rstrip("/")
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, "", ""))


def quote_path_segment(value: Any) -> str:
    """Validate and quote a value interpolated into a URL path.

    Floppy media IDs and source names are simple identifiers. Rejecting
    anything else keeps ``..`` and encoded slashes out of API paths.
    """
    text = str(value)
    if not text or not all(char.isalnum() or char in "-_" for char in text):
        raise ValueError("invalid URL path segment")
    return quote(text, safe="")


def parse_datetime(value: Any) -> datetime | None:
    """Parse a Floppy datetime, tolerating date-only ISO strings."""
    if value in (None, ""):
        return None
    try:
        parsed = datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=datetime.now().astimezone().tzinfo)
    return parsed


def is_all_day(value: datetime) -> bool:
    """Floppy represents date-only releases with end-of-day or midnight times."""
    # Keep the wall-clock time exactly as Floppy supplied it. Converting to
    # the host timezone would turn midnight -05:00 into 05:00 UTC and lose the
    # date-only signal on CI or an HA host in another timezone.
    if value.minute == 59 and value.second == 59:
        return True
    return (value.hour, value.minute) in _DATE_ONLY_TIMES and value.second == 0
